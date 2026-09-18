#!/usr/bin/env bash
# Create the demo site's EC2 box, from the dev machine.
#
# The owm-deploy-sandbox pattern: no inbound SSH port; the box joins Session Manager
# through the account's SSM instance profile and `ssh pit` tunnels over it. Inbound is
# 80/443 only, for nginx. The Elastic IP is the stable target for the site's A record.
#
# Prereqs: deploy/box.env filled in, `aws sso login --profile <PIT_AWS_PROFILE>`, and the
# session-manager-plugin installed locally.
#
# Re-running reuses the keypair and security group, but run-instances is not guarded:
# every run launches a NEW box. Launch once; to rebuild, terminate the old one first.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -f "$HERE/box.env" ]]; then
  echo "ERROR: $HERE/box.env not found. Copy box.env.example to box.env and fill it in." >&2
  exit 1
fi
# shellcheck source=/dev/null
source "$HERE/box.env"
: "${PIT_AWS_PROFILE:?set PIT_AWS_PROFILE in box.env}"
: "${PIT_BOX_VPC:?set PIT_BOX_VPC in box.env}"
: "${PIT_BOX_SUBNET:?set PIT_BOX_SUBNET in box.env}"
: "${PIT_BOX_IAM_PROFILE:?set PIT_BOX_IAM_PROFILE in box.env}"
: "${PIT_DOMAIN:?set PIT_DOMAIN in box.env}"

# --- the recipe -------------------------------------------------------------------------
REGION="af-south-1"
# 2 GiB: two uvicorn workers with sympy loaded plus a Deno render per page. A micro's
# 1 GiB leaves no headroom for a burst of class sets.
INSTANCE_TYPE="t3.small"
KEY_NAME="pit-box"
KEY_PATH="$HOME/.ssh/pit-box.pem"
SG_NAME="pit-box"
NAME_TAG="pit-box"
ROOT_GB="16"                         # repo + venv + Python + Deno cache + logs
SSH_CONFIG="$HOME/.ssh/config"

aws() { command aws --profile "$PIT_AWS_PROFILE" --region "$REGION" "$@"; }
say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "Resolving Ubuntu 24.04 (amd64) AMI"
AMI=$(aws ssm get-parameter \
  --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
  --query 'Parameter.Value' --output text)
echo "AMI: $AMI"

if [[ -f "$KEY_PATH" ]]; then
  say "Keypair present at $KEY_PATH, reusing"
elif aws ec2 describe-key-pairs --key-names "$KEY_NAME" >/dev/null 2>&1; then
  echo "ERROR: AWS keypair '$KEY_NAME' exists but $KEY_PATH is missing (the private key" >&2
  echo "       can't be recovered). Delete the AWS keypair or pick another KEY_NAME." >&2
  exit 1
else
  say "Creating keypair '$KEY_NAME' -> $KEY_PATH"
  aws ec2 create-key-pair --key-name "$KEY_NAME" \
    --query 'KeyMaterial' --output text > "$KEY_PATH"
  chmod 600 "$KEY_PATH"
fi

if SG=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=$SG_NAME" \
          "Name=vpc-id,Values=$PIT_BOX_VPC" --query 'SecurityGroups[0].GroupId' \
          --output text 2>/dev/null) && [[ "$SG" != "None" && -n "$SG" ]]; then
  say "Security group '$SG_NAME' present: $SG"
else
  say "Creating security group '$SG_NAME'"
  SG=$(aws ec2 create-security-group --group-name "$SG_NAME" --vpc-id "$PIT_BOX_VPC" \
        --description "pit demo box: nginx HTTP/HTTPS ingress; shell via SSM (no SSH port)" \
        --query 'GroupId' --output text)
  aws ec2 authorize-security-group-ingress --group-id "$SG" \
    --ip-permissions \
      'IpProtocol=tcp,FromPort=80,ToPort=80,IpRanges=[{CidrIp=0.0.0.0/0,Description=http}]' \
      'IpProtocol=tcp,FromPort=443,ToPort=443,IpRanges=[{CidrIp=0.0.0.0/0,Description=https}]' \
    >/dev/null
  echo "SG: $SG (80/443 open, egress default-all)"
fi

say "Launching $INSTANCE_TYPE"
INSTANCE_ID=$(aws ec2 run-instances \
  --image-id "$AMI" \
  --instance-type "$INSTANCE_TYPE" \
  --key-name "$KEY_NAME" \
  --security-group-ids "$SG" \
  --subnet-id "$PIT_BOX_SUBNET" \
  --iam-instance-profile "Name=$PIT_BOX_IAM_PROFILE" \
  --block-device-mappings \
    "DeviceName=/dev/sda1,Ebs={VolumeSize=$ROOT_GB,VolumeType=gp3,DeleteOnTermination=true}" \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$NAME_TAG}]" \
  --query 'Instances[0].InstanceId' --output text)
echo "Instance: $INSTANCE_ID"

say "Waiting for running state"
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"

say "Allocating + associating Elastic IP"
ALLOC_ID=$(aws ec2 allocate-address --domain vpc \
  --tag-specifications "ResourceType=elastic-ip,Tags=[{Key=Name,Value=$NAME_TAG}]" \
  --query 'AllocationId' --output text)
aws ec2 associate-address --instance-id "$INSTANCE_ID" --allocation-id "$ALLOC_ID" >/dev/null
EIP=$(aws ec2 describe-addresses --allocation-ids "$ALLOC_ID" \
  --query 'Addresses[0].PublicIp' --output text)
echo "Elastic IP: $EIP"

if grep -q '>>> pit-box SSM access >>>' "$SSH_CONFIG" 2>/dev/null; then
  say "ssh config already has a pit-box block, leaving it (check HostName = $INSTANCE_ID)"
else
  say "Appending 'Host pit' block to $SSH_CONFIG"
  cat >> "$SSH_CONFIG" <<SSH

# >>> pit-box SSM access >>>
Host pit
    HostName $INSTANCE_ID
    User ubuntu
    IdentityFile $KEY_PATH
    ProxyCommand sh -c "aws ssm start-session --target %h --document-name AWS-StartSSHSession --parameters 'portNumber=%p' --region $REGION --profile $PIT_AWS_PROFILE"
# <<< pit-box SSM access <<<
SSH
fi

say "Done"
cat <<NEXT
  Instance  : $INSTANCE_ID
  Elastic IP: $EIP
  Shell     : ssh pit   (SSM can take a minute or two after boot to register)

Next:
  1. DNS: an A record  $PIT_DOMAIN  ->  $EIP
  2. bash deploy/add-deploy-key.sh   (the repo is private)
  3. Clone and bring it up (see deploy/README.md):
       scp deploy/box.env pit:/tmp/box.env
       ssh pit 'git clone git@github.com:WDMarais/problem-instantiation-tool.git \\
                && mv /tmp/box.env problem-instantiation-tool/deploy/box.env \\
                && bash problem-instantiation-tool/deploy/bootstrap.sh'
NEXT
