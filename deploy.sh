#!/bin/bash

# RUN THIS IN YOUR PROJECT FOLDER
echo "🚀 Deploying to GitHub..."

# 1. Initialize (if needed)
git init
git add .

# 2. First Commit
git commit -m "🎉 Complete AI Adoption Dashboard

Full-stack: Streamlit + FastAPI + PostgreSQL + OpenAI
Dockerized, tested, production-ready
Hello Group internship portfolio project"

# 3. Create & Push to GitHub
REPO_NAME="ai-adoption-dashboard"
USERNAME="ndwandwesmiso364" # Updated to your actual GitHub username

git remote add origin https://github.com/$USERNAME/$REPO_NAME.git || git remote set-url origin https://github.com/$USERNAME/$REPO_NAME.git

# Create repo on GitHub if it doesn't exist (via API - optional, requires token)
# curl -H "Authorization: token YOUR_GITHUB_TOKEN" https://api.github.com/user/repos -d '{"name":"'$REPO_NAME'", "description":"AI adoption dashboard for Hello Group internship", "public":true}'

git branch -M main
git push -u origin main

echo "✅ Repo live: https://github.com/$USERNAME/$REPO_NAME"
echo "📱 Deploy to Streamlit: share.streamlit.io → Connect GitHub repo"
