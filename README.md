# OMIS Inbox Pulling Service

As described in the document "DDMS-ISDF-SP-24-1-0032-A System Specification-SANITIZED.docx" per client preliminary specifications on the project's execution.
The objective of this component is to check a list of files pending to be downloaded from the QA_MESSAGE table, to pull/download them from a sharing folder, import and store them in the system. In addition, this service will relate to this new file reference the metadata received in the message from the API and/or from the context.
---
## Functional details

- Requests are get and require no params<br>
- Files are saved with whatever extension they come as. not with the extension suggested by client requisites in Table 12, page 52, "Locations for each message-type" table<br>
- The files are not downloaded as we don't know what file system we will work with. Files are fetched locally.<br>

---
## How to upload input files to temp PV
Upload through the console tooldbar "Manage files" in azure portal (https://portal.azure.com)<br>
Check they have been copied with command ```ls ```<br>
Put them inside the PV with ```kubectl cp [filename] raw-layer/raw-layer-server-raw-layer-server-6b8bf9f86d-797lv:/usr/share/nginx/html/[filename]```


---
## Local Execution

---
## Dev Execution

# bitbucket-pipelines.yaml
Automatically pushes the dockerimage to dockerhub so that argo cd can catch it to mount and deploy<br>
Bitbucket needs to be configured properly to do this by enabling pipelines.<br>
Secret needs to be created in the kubernetes cluster as such ```kubectl create secret docker-registry dockerhub-pulling-secret --docker-username=<username> --docker-password=<password> --docker-email=<email> -n omis-pulling-service```



---
## Deploy
```bash
# Genero un token desde bitbucket, dentro de repo: Repository Settings/Access tokens

# Añado el repo a argo:
# ATCTT3xFfGN00U3RAPhAMJNKNFJc0tLPFfIWfYOdfv5Zvg45nnauf6n_PINkv_cQLBGPMsbICB4XbNP8YcvF7t1LXmg0F9Eo1q1qLAfH6BE3gwoAatDldSuHqRTTUl78Z56WtREpxPOURXfJY6FF-1yx72e10TQR_WMyEuPGloGg_GwYy7vmAto=AAE91280
# Genero la imagen y la guardo en acrairbusisdf
argocd repo add https://bitbucket.org/indizen/omis_pulling_api.git \
  --username x-token-auth \
  --password ATCTT3xFfGN00U3RAPhAMJNKNFJc0tLPFfIWfYOdfv5Zvg45nnauf6n_PINkv_cQLBGPMsbICB4XbNP8YcvF7t1LXmg0F9Eo1q1qLAfH6BE3gwoAatDldSuHqRTTUl78Z56WtREpxPOURXfJY6FF-1yx72e10TQR_WMyEuPGloGg_GwYy7vmAto=AAE91280


  
# Creo y subo la image a acrairbusisdf
az acr  build --registry acrairbusisdf -t acrairbusisdf.azurecr.io/omis-inbox-api:1.0.0 .
```
