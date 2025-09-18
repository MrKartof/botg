# Account Generator Bot - Discord Bot

## Overview
This is a Discord bot for managing and distributing account credentials through a database. The bot provides commands for users to generate accounts and administrators to manage stock, subscriptions, and user permissions.

## Project Architecture
- **Language**: Python 3.11
- **Framework**: discord.py 2.4.0
- **Database**: SQLite with SQLAlchemy ORM (async)
- **Dependencies**: 
  - discord.py - Discord API wrapper
  - SQLAlchemy - Database ORM
  - aiosqlite - Async SQLite driver

## Key Features
- Account generation with free/premium tiers
- User subscription management
- Cooldown system for commands
- Admin controls for stock management
- Blacklist functionality
- Database-driven persistence

## File Structure
- `main.py` - Main bot file with Discord commands
- `src/database.py` - Database models and operations
- `src/utils.py` - Utility functions
- `config.json` - Configuration file (needs Discord bot token)

## Setup Requirements
1. Discord Bot Token - Required for bot to connect to Discord
2. Guild ID - Discord server where bot will operate
3. Channel IDs - Channels where gen commands can be used
4. Role IDs - Admin roles and user permission roles

## Current State
- Python 3.11 installed with all dependencies
- Project structure organized
- Ready for configuration and deployment

## Recent Changes
- 2024-12-19: Initial setup completed, dependencies installed
- Project imported from GitHub repository
- Environment configured for Replit deployment
- 2025-09-12: Enhanced Discord bot with dynamic panel system and vouching features:
  - Removed non-working $purge command
  - Implemented dynamic panel system that auto-generates buttons based on available services
  - Added comprehensive vouching system with 15-second delay, 20-minute vouch window
  - Added temporary blacklisting (60 minutes) for users who fail to vouch
  - Added database migration for new vouching fields
  - Integrated vouch monitoring in channel 1414875343772450918
  - Added automatic restock notifications to channel 1416158802356600883 with role ping 1416158085839589456
  - Added /delete-service command for complete service removal from the bot
- 2025-09-13: Transformed vouching system from mandatory to optional leaderboard-based:
  - **MAJOR CHANGE**: Removed mandatory vouching requirements from account generation
  - Replaced punitive vouching system with positive incentive-based leaderboard
  - Added vouch_count tracking to user database with migration
  - Created /send-leaderboard command for admins to deploy leaderboard panels
  - Implemented auto-refresh leaderboard functionality with designated channel support (1416491068567978054)
  - Updated vouch handler to increment leaderboard scores instead of clearing requirements
  - Removed temporary blacklisting and vouch timer penalties
  - Account generation now includes optional vouch invitation instead of mandatory requirements
  - Leaderboard displays top 10 users with trophy emojis and encourages community participation
- 2025-09-13: Added comprehensive welcome system:
  - Implemented automatic welcome messages for new members
  - Auto-assign member role (1414875174657855588) on server join
  - Fancy welcome embeds with user profile pictures and server stats
  - Welcome messages sent to dedicated channel (1414875280602038272)
  - Professional greeting system with member mentions and timestamps

## User Preferences
- None set yet

## Notes
- This is a Discord bot application (not a web frontend)
- Runs as a persistent service when deployed
- Uses SQLite database for local storage