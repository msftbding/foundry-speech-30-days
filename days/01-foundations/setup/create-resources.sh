#!/usr/bin/env bash
# Day 1: create the Azure resources used by Foundry Speech in 30 Days.
#
# Creates: one resource group, two Foundry resources (S0) in two regions,
# and speech role assignments for the signed-in user. Writes .env if absent.
#
# Prerequisites: Azure CLI, `az login`, permission to create resources.
# Override defaults with environment variables, for example:
#   PRIMARY_REGION=swedencentral SECONDARY_REGION=westeurope bash create-resources.sh
set -euo pipefail

RESOURCE_GROUP="${RESOURCE_GROUP:-rg-speech30}"
PRIMARY_REGION="${PRIMARY_REGION:-eastus2}"
SECONDARY_REGION="${SECONDARY_REGION:-westus2}"
# Resource names double as custom subdomains, so they must be globally unique.
SUFFIX="${SUFFIX:-$(LC_ALL=C tr -dc 'a-z0-9' </dev/urandom | head -c 6)}"
PRIMARY_NAME="${PRIMARY_NAME:-speech30-${SUFFIX}-${PRIMARY_REGION}}"
SECONDARY_NAME="${SECONDARY_NAME:-speech30-${SUFFIX}-${SECONDARY_REGION}}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
ENV_FILE="${REPO_ROOT}/.env"

echo "Subscription: $(az account show --query name -o tsv)"
echo "Resource group: ${RESOURCE_GROUP}"
echo "Primary:   ${PRIMARY_NAME} (${PRIMARY_REGION})"
echo "Secondary: ${SECONDARY_NAME} (${SECONDARY_REGION})"
read -r -p "Create these resources? [y/N] " answer
[[ "${answer}" == "y" || "${answer}" == "Y" ]] || { echo "Cancelled."; exit 0; }

az group create --name "${RESOURCE_GROUP}" --location "${PRIMARY_REGION}" --output none

create_resource() {
  local name="$1" region="$2"
  az cognitiveservices account create \
    --name "${name}" \
    --resource-group "${RESOURCE_GROUP}" \
    --kind AIServices \
    --sku S0 \
    --location "${region}" \
    --custom-domain "${name}" \
    --yes \
    --output none
  echo "Created ${name}"
}

assign_roles() {
  local name="$1" user_id scope
  user_id="$(az ad signed-in-user show --query id -o tsv)"
  scope="$(az cognitiveservices account show --name "${name}" --resource-group "${RESOURCE_GROUP}" --query id -o tsv)"
  for role in "Cognitive Services Speech User" "Cognitive Services User"; do
    az role assignment create --assignee "${user_id}" --role "${role}" --scope "${scope}" --output none \
      || echo "Could not assign '${role}' on ${name}; ask a subscription owner to assign it."
  done
}

get_key() {
  az cognitiveservices account keys list --name "$1" --resource-group "${RESOURCE_GROUP}" --query key1 -o tsv
}

create_resource "${PRIMARY_NAME}" "${PRIMARY_REGION}"
create_resource "${SECONDARY_NAME}" "${SECONDARY_REGION}"
assign_roles "${PRIMARY_NAME}"
assign_roles "${SECONDARY_NAME}"

if [[ -f "${ENV_FILE}" ]]; then
  echo ".env already exists and was left unchanged. Set these values in it:"
  echo "  SPEECH_REGION=${PRIMARY_REGION}  SPEECH_RESOURCE_NAME=${PRIMARY_NAME}"
  echo "  SPEECH_REGION_2=${SECONDARY_REGION}  SPEECH_RESOURCE_NAME_2=${SECONDARY_NAME}"
  echo "Get each key with:"
  echo "  az cognitiveservices account keys list --name <name> --resource-group ${RESOURCE_GROUP} --query key1 -o tsv"
else
  umask 077
  cat >"${ENV_FILE}" <<EOF
SPEECH_KEY=$(get_key "${PRIMARY_NAME}")
SPEECH_REGION=${PRIMARY_REGION}
SPEECH_RESOURCE_NAME=${PRIMARY_NAME}

SPEECH_KEY_2=$(get_key "${SECONDARY_NAME}")
SPEECH_REGION_2=${SECONDARY_REGION}
SPEECH_RESOURCE_NAME_2=${SECONDARY_NAME}

SPEECH_VOICE=en-US-AvaMultilingualNeural
EOF
  echo "Wrote ${ENV_FILE}"
fi

echo "Done. Next: python days/01-foundations/python/hello_speech.py"
echo "To remove everything later: az group delete --name ${RESOURCE_GROUP}"
