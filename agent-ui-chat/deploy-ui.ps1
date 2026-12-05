$RESOURCE_GROUP     = "rg-demo-mailsender-dev-eastus2"
$ACR_NAME           = "crgdocanalyzerdeveastus2"
$CONTAINER_APP_NAME = "cae-docanalyzer-ui-dev-eastus2"     # UI app
$IMAGE_TAG          = Get-Date -Format "yyyyMMddHHmmss"
$IMAGE              = "$ACR_NAME.azurecr.io/react-redagent-frontend:$IMAGE_TAG"

# Safety check: only continue with an nginx (front-end) Dockerfile
if (-not (Select-String -Path .\Dockerfile -Pattern "^FROM .*nginx" -Quiet)) {
    Write-Host "This Dockerfile does not use nginx. Wrong folder?" -ForegroundColor Red; return
}

az acr login --name $ACR_NAME
if ($LASTEXITCODE -ne 0) { Write-Host "Registry login failed." -ForegroundColor Red; return }

docker build --platform linux/amd64 -t $IMAGE .
if ($LASTEXITCODE -ne 0) { Write-Host "Build failed. Nothing was deployed." -ForegroundColor Red; return }

docker push $IMAGE
if ($LASTEXITCODE -ne 0) { Write-Host "Push failed. Nothing was deployed." -ForegroundColor Red; return }

az containerapp update -n $CONTAINER_APP_NAME -g $RESOURCE_GROUP --image $IMAGE
if ($LASTEXITCODE -ne 0) { Write-Host "Deployment failed." -ForegroundColor Red; return }

az containerapp revision list -n $CONTAINER_APP_NAME -g $RESOURCE_GROUP -o table
Write-Host "Deployed $IMAGE" -ForegroundColor Green