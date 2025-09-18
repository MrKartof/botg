import discord
import json
import time
from typing import Dict, Optional
import asyncio

# Auto-role management system
class AutoRoleManager:
    def __init__(self, bot, config):
        self.bot = bot
        self.config = config
        
        # Invite tracking cache for performance
        self.invite_cache: Dict[str, dict] = {}  # invite_code -> {inviter_id, uses, max_uses, etc}
        self.user_invite_counts: Dict[int, int] = {}  # user_id -> total_invite_uses
        self.cache_last_updated: float = 0
        self.cache_ttl: int = 300  # 5 minutes cache TTL
        
    async def create_auto_roles(self):
        """Create auto-assignable roles if they don't exist"""
        try:
            guild = self.bot.get_guild(self.config["guild-id"])
            if not guild:
                print("Guild not found for auto-role creation")
                return
            
            # Check each role in config and create if needed
            for role_config in self.config["roles"]:
                if role_config.get("auto-assign") and not role_config.get("id"):
                    # Role needs to be created
                    role_name = role_config["name"]
                    
                    # Check if role already exists
                    existing_role = discord.utils.get(guild.roles, name=role_name)
                    if existing_role:
                        # Update config with existing role ID
                        role_config["id"] = existing_role.id
                        auto_assign_type = role_config["auto-assign"]
                        self.config["auto-roles"][f"{auto_assign_type}-role"] = existing_role.id
                        print(f"Found existing role: {role_name} (ID: {existing_role.id})")
                    else:
                        # Create new role
                        try:
                            new_role = await guild.create_role(
                                name=role_name,
                                reason=f"Auto-created for {role_config['description']}"
                            )
                            role_config["id"] = new_role.id
                            auto_assign_type = role_config["auto-assign"]
                            self.config["auto-roles"][f"{auto_assign_type}-role"] = new_role.id
                            print(f"Created new role: {role_name} (ID: {new_role.id})")
                        except Exception as e:
                            print(f"Error creating role {role_name}: {e}")
            
            # Save updated config
            with open('config.json', 'w') as f:
                json.dump(self.config, f, indent=4)
                
        except Exception as e:
            print(f"Error creating auto-roles: {e}")

    async def initialize_invite_cache(self):
        """Initialize the invite cache on startup"""
        try:
            print("Initializing invite cache...")
            success = await self.refresh_invite_cache()
            if success:
                print("Invite cache initialized successfully")
            else:
                print("Failed to initialize invite cache")
        except Exception as e:
            print(f"Error initializing invite cache: {e}")

    async def refresh_invite_cache(self):
        """Refresh the invite cache with current server data"""
        try:
            guild = self.bot.get_guild(self.config["guild-id"])
            if not guild:
                return False
            
            # Fetch all current invites
            invites = await guild.invites()
            
            # Clear and rebuild cache
            self.invite_cache.clear()
            self.user_invite_counts.clear()
            
            # Build invite cache and user counts
            for invite in invites:
                if invite.inviter:
                    invite_data = {
                        'inviter_id': invite.inviter.id,
                        'uses': invite.uses or 0,
                        'max_uses': invite.max_uses,
                        'created_at': invite.created_at.timestamp() if invite.created_at else 0
                    }
                    self.invite_cache[invite.code] = invite_data
                    
                    # Add to user's total count
                    user_total = self.user_invite_counts.get(invite.inviter.id, 0)
                    self.user_invite_counts[invite.inviter.id] = user_total + (invite.uses or 0)
            
            self.cache_last_updated = time.time()
            print(f"Invite cache refreshed: {len(self.invite_cache)} invites, {len(self.user_invite_counts)} users")
            return True
            
        except Exception as e:
            print(f"Error refreshing invite cache: {e}")
            return False

    async def get_user_invite_count(self, user_id: int):
        """Get the number of invites a user has created (cached)"""
        try:
            # Check if cache needs refresh
            current_time = time.time()
            if current_time - self.cache_last_updated > self.cache_ttl:
                await self.refresh_invite_cache()
            
            # Return cached count
            return self.user_invite_counts.get(user_id, 0)
            
        except Exception as e:
            print(f"Error getting cached invite count for user {user_id}: {e}")
            return 0

    async def update_invite_cache_on_join(self, member):
        """Update invite cache when a member joins to track which invite was used"""
        try:
            guild = self.bot.get_guild(self.config["guild-id"])
            if not guild:
                return None
            
            # Get fresh invites to compare with cache
            current_invites = await guild.invites()
            used_invite = None
            
            # Find which invite had its uses incremented
            for invite in current_invites:
                if invite.code in self.invite_cache:
                    cached_uses = self.invite_cache[invite.code]['uses']
                    current_uses = invite.uses or 0
                    
                    if current_uses > cached_uses:
                        # This invite was used
                        used_invite = invite
                        
                        # Update cache with new use count
                        self.invite_cache[invite.code]['uses'] = current_uses
                        
                        # Update user's total count
                        if invite.inviter:
                            old_total = self.user_invite_counts.get(invite.inviter.id, 0)
                            self.user_invite_counts[invite.inviter.id] = old_total + (current_uses - cached_uses)
                            
                            # Update the inviter's auto-roles
                            await self.update_user_auto_roles(invite.inviter.id)
                            print(f"Updated invite count for {invite.inviter.display_name}: +{current_uses - cached_uses}")
                        break
            
            return used_invite
            
        except Exception as e:
            print(f"Error updating invite cache on member join: {e}")
            return None

    async def get_user_boost_count(self, user_id: int):
        """Get the number of boosts a user has"""
        try:
            guild = self.bot.get_guild(self.config["guild-id"])
            if not guild:
                return 0
            
            member = guild.get_member(user_id)
            if not member:
                return 0
            
            # Check if user has manually assigned Mega Booster role (2+ boosts)
            mega_booster_role_id = self.config["auto-roles"]["mega-booster-role"]
            if mega_booster_role_id:
                mega_booster_role = guild.get_role(mega_booster_role_id)
                if mega_booster_role and mega_booster_role in member.roles:
                    return 2  # Manually assigned mega booster (2+ boosts)
            
            # Check if user is a regular booster (1 boost)
            if member.premium_since:
                return 1
            return 0
        except Exception as e:
            print(f"Error getting boost count for user {user_id}: {e}")
            return 0

    async def check_user_status_link(self, user):
        """Check if user has the required Discord link in their status"""
        try:
            if not user.activities:
                return False
            
            required_link = self.config.get("required-status-link", "")
            if not required_link:
                return False
            
            for activity in user.activities:
                if hasattr(activity, 'state') and activity.state:
                    if required_link in activity.state:
                        return True
                if hasattr(activity, 'details') and activity.details:
                    if required_link in activity.details:
                        return True
                if hasattr(activity, 'name') and activity.name:
                    if required_link in activity.name:
                        return True
            
            return False
        except Exception as e:
            print(f"Error checking user status link: {e}")
            return False

    async def get_highest_priority_role(self, user_id: int):
        """Get the highest priority role a user should have based on their status/invites/boosts"""
        try:
            guild = self.bot.get_guild(self.config["guild-id"])
            if not guild:
                return None
            
            member = guild.get_member(user_id)
            if not member:
                return None
            
            # Check boost count first (highest priority)
            # Note: Mega Booster role is manually managed, not auto-assigned
            boost_count = await self.get_user_boost_count(user_id)
            if boost_count >= 2:
                # User has Mega Booster role (manually assigned) - don't auto-assign anything
                return None
            elif boost_count >= 1:
                return self.config["auto-roles"]["booster-role"]
            
            # Check invite count
            invite_count = await self.get_user_invite_count(user_id)
            if invite_count >= 3:
                return self.config["auto-roles"]["invite-3-role"]
            elif invite_count >= 2:
                return self.config["auto-roles"]["invite-2-role"]
            elif invite_count >= 1:
                return self.config["auto-roles"]["invite-1-role"]
            
            # Check status link (lowest priority)
            if await self.check_user_status_link(member):
                return self.config["auto-roles"]["status-link-role"]
            
            return None
        except Exception as e:
            print(f"Error getting highest priority role for user {user_id}: {e}")
            return None

    async def update_user_auto_roles(self, user_id: int):
        """Update a user's auto-assigned roles based on their current status"""
        try:
            guild = self.bot.get_guild(self.config["guild-id"])
            if not guild:
                return
            
            member = guild.get_member(user_id)
            if not member:
                return
            
            # Get auto-role IDs (excluding manually managed Mega Booster role)
            auto_role_ids = [role_id for role_key, role_id in self.config["auto-roles"].items() 
                           if role_id and role_key != "mega-booster-role"]
            
            # Get current auto-roles the user has (excluding manually managed ones)
            current_auto_roles = [role for role in member.roles if role.id in auto_role_ids]
            
            # Check if user has manually assigned Mega Booster role
            mega_booster_role_id = self.config["auto-roles"]["mega-booster-role"]
            has_mega_booster = False
            if mega_booster_role_id:
                mega_booster_role = guild.get_role(mega_booster_role_id)
                if mega_booster_role and mega_booster_role in member.roles:
                    has_mega_booster = True
            
            # If user has Mega Booster role, don't touch any auto-roles (manual management)
            if has_mega_booster:
                print(f"{member.display_name} has Mega Booster role - skipping auto-role management")
                return
            
            # Get the highest priority role they should have
            target_role_id = await self.get_highest_priority_role(user_id)
            
            if target_role_id:
                target_role = guild.get_role(target_role_id)
                if target_role:
                    # Always remove all auto-roles first, then ensure target role is present
                    roles_to_remove = [role for role in current_auto_roles if role.id != target_role_id]
                    try:
                        if roles_to_remove:
                            await member.remove_roles(*roles_to_remove, reason="Auto-role cleanup - removing lower priority roles")
                        
                        if target_role not in member.roles:
                            await member.add_roles(target_role, reason="Auto-role assignment")
                            print(f"Assigned {member.display_name} role: {target_role.name}")
                        elif roles_to_remove:
                            print(f"Cleaned up lower priority roles for {member.display_name}, kept: {target_role.name}")
                    except Exception as e:
                        print(f"Error updating roles for {member.display_name}: {e}")
            else:
                # Remove all auto-roles if they don't qualify for any
                if current_auto_roles:
                    try:
                        await member.remove_roles(*current_auto_roles, reason="No longer qualifies for auto-roles")
                        print(f"Removed auto-roles from {member.display_name}")
                    except Exception as e:
                        print(f"Error removing auto-roles from {member.display_name}: {e}")
                        
        except Exception as e:
            print(f"Error updating auto-roles for user {user_id}: {e}")

    def setup_event_handlers(self):
        """Set up event handlers for auto-role system"""
        
        async def on_presence_update(before, after):
            """Monitor presence changes for status link detection"""
            try:
                if before.id == after.id and before.activities != after.activities:
                    # User's activities/status changed, check if they need role updates
                    await self.update_user_auto_roles(after.id)
            except Exception as e:
                print(f"Error in presence update handler: {e}")

        async def on_member_update(before, after):
            """Monitor member updates for boost status changes and Mega Booster role changes"""
            try:
                # Check for boost status changes
                if before.premium_since != after.premium_since:
                    # User's boost status changed, update their roles
                    await self.update_user_auto_roles(after.id)
                
                # Check for Mega Booster role changes (manual assignment/removal)
                mega_booster_role_id = self.config["auto-roles"]["mega-booster-role"]
                if mega_booster_role_id:
                    before_has_mega = any(role.id == mega_booster_role_id for role in before.roles)
                    after_has_mega = any(role.id == mega_booster_role_id for role in after.roles)
                    
                    if before_has_mega != after_has_mega:
                        # Mega Booster role was added or removed, update their auto-roles
                        await self.update_user_auto_roles(after.id)
                        print(f"Mega Booster role {'added to' if after_has_mega else 'removed from'} {after.display_name}, updating auto-roles")
            except Exception as e:
                print(f"Error in member update handler: {e}")

        async def on_invite_create(invite):
            """Monitor invite creation"""
            try:
                if invite.inviter:
                    # Update the inviter's roles when they create an invite
                    await self.update_user_auto_roles(invite.inviter.id)
            except Exception as e:
                print(f"Error in invite create handler: {e}")

        async def on_member_join(member):
            """Monitor member joins to track invite usage"""
            try:
                if member.guild.id == self.config["guild-id"]:
                    # Use cached invite tracking to find which invite was used
                    used_invite = await self.update_invite_cache_on_join(member)
                    
                    if used_invite and used_invite.inviter:
                        print(f"Member {member.display_name} joined using invite from {used_invite.inviter.display_name}")
                    else:
                        print(f"Member {member.display_name} joined but couldn't determine invite source")
            except Exception as e:
                print(f"Error in member join handler: {e}")
        
        # Register event handlers by overriding existing handlers
        # Store original handlers if they exist
        original_presence_update = getattr(self.bot, 'on_presence_update', None)
        original_member_update = getattr(self.bot, 'on_member_update', None)
        original_invite_create = getattr(self.bot, 'on_invite_create', None)
        original_member_join = getattr(self.bot, 'on_member_join', None)
        
        # Create wrapper functions that call both original and our handlers
        async def wrapped_presence_update(before, after):
            if original_presence_update:
                await original_presence_update(before, after)
            await on_presence_update(before, after)
            
        async def wrapped_member_update(before, after):
            if original_member_update:
                await original_member_update(before, after)
            await on_member_update(before, after)
            
        async def wrapped_invite_create(invite):
            if original_invite_create:
                await original_invite_create(invite)
            await on_invite_create(invite)
            
        async def wrapped_member_join(member):
            if original_member_join:
                await original_member_join(member)
            await on_member_join(member)
        
        # Assign the wrapped handlers to the bot
        self.bot.on_presence_update = wrapped_presence_update
        self.bot.on_member_update = wrapped_member_update
        self.bot.on_invite_create = wrapped_invite_create
        self.bot.on_member_join = wrapped_member_join
        
        print("Auto-role event handlers registered")