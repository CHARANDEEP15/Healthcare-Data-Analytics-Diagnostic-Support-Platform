#!/bin/bash

# AI Skin Disease Detector - Quick Deploy Script
# This script helps you push your code to GitHub

echo "🚀 AI Skin Disease Detector - Deployment Helper"
echo "=============================================="
echo ""

# Check if git remote exists
if git remote | grep -q "origin"; then
    echo "✅ Git remote 'origin' already exists"
    REMOTE_URL=$(git remote get-url origin)
    echo "   Remote URL: $REMOTE_URL"
    echo ""
else
    echo "❌ No git remote found. Please add one:"
    echo ""
    echo "Run this command (replace YOUR_USERNAME):"
    echo "git remote add origin https://github.com/YOUR_USERNAME/skin-disease-detector.git"
    echo ""
    exit 1
fi

echo "📦 Adding all changes..."
git add .

echo ""
echo "💬 Enter commit message (or press Enter for default):"
read -r COMMIT_MSG

if [ -z "$COMMIT_MSG" ]; then
    COMMIT_MSG="Update app - $(date +%Y-%m-%d)"
fi

echo ""
echo "✍️  Committing: $COMMIT_MSG"
git commit -m "$COMMIT_MSG"

echo ""
echo "🚀 Pushing to GitHub..."
git push -u origin master

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Successfully deployed to GitHub!"
    echo ""
    echo "📝 Next steps:"
    echo "1. Go to https://share.streamlit.io"
    echo "2. Click 'New app'"
    echo "3. Select your repository"
    echo "4. Add your API key in secrets"
    echo "5. Click 'Deploy!'"
    echo ""
    echo "📖 Full guide: See DEPLOYMENT.md"
else
    echo ""
    echo "❌ Push failed. Please check errors above."
    echo ""
    echo "Common fixes:"
    echo "- Make sure you've created the GitHub repository"
    echo "- Check your git credentials"
    echo "- Try: git push --set-upstream origin master"
fi

