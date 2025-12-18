#!/bin/bash

echo "--- Salesforce AI Data Builder MCP Setup ---"

# Step 1: Install Salesforce CLI if missing
if ! command -v sf &> /dev/null
then
    echo "Installing Salesforce CLI..."
    npm install -g @salesforce/cli
else
    echo "Salesforce CLI already installed."
fi

# Step 2: Prompt for Org Login
echo ""
echo "Please log in to your Salesforce Org (this will open a browser window):"
sf org login web -a my-data-builder-org

# Step 3: Display MCP Configuration for Cursor/VS Code
echo ""
echo "----------------------------------------------------"
echo "MCP CONFIGURATION (Add this to your IDE Settings)"
echo "----------------------------------------------------"
echo '{
  "mcpServers": {
    "salesforce": {
      "command": "npx",
      "args": ["-y", "@salesforce/mcp", "--orgs", "my-data-builder-org", "--toolsets", "metadata,data"]
    },
    "magic": {
      "command": "npx",
      "args": ["-y", "@21st-dev/magic-mcp"]
    }
  }
}'
echo "----------------------------------------------------"
echo ""
echo "Setup Complete! You can now use Salesforce tools directly in your AI chat."
