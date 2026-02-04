#!/bin/bash

# Pass environment variables to cron
printenv | grep -v "no_proxy" >> /etc/environment

# Start cron daemon in foreground
echo "Starting lead gen scheduler..."
echo "Sourcer runs daily at 6:00 AM"
echo "Scorer runs daily at 7:00 AM"

# Run cron in foreground and tail logs
cron && tail -f /var/log/cron.log
