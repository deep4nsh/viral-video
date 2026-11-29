#!/bin/bash
set -e
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
cd /Users/deepansh/viral-video
/Users/deepansh/viral-video/.venv/bin/python3 /Users/deepansh/viral-video/daily_cron_runner.py
