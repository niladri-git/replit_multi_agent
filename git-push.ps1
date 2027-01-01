##
## Script to push a local Git branch to remote git repository
##
## Usage: .\git-push.ps1
##

param(
    [Parameter(Mandatory=$true)]
    [string]$commitMessage
)


# Add the local changes to the staging area

Write-Host ""
Write-Host "## Add the local changes to the staging area ##"

git add .


# Commit the changes with a message

Write-Host ""
Write-Host "## Commit the changes with a message ##"

git commit -m "$commitMessage"


# Push the changes to the remote repository

Write-Host ""
Write-Host "## Push the changes to the remote repository ##"

git push origin HEAD


Write-Host ""
Write-Host "## Changes have been pushed to the remote repository. ##"
Write-Host ""

# Print the latest commit details

Write-Host "## Latest commit details: ##"
git log -1

Write-Host ""