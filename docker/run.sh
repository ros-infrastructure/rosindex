#!/bin/bash
SCRIPT_DIR=`dirname $( readlink -m $( type -p $0 ))`

# Ensure your SSH private key has been added to the ssh-agent as follows:
# ssh-add /home/$USER/.ssh/id_rsa

# Example Usage:
# ./run.sh make build

COMMAND=''
INTERACTIVE='-it'
if [ -z "$1" ]
then
  COMMAND="bash"
else
  COMMAND=$@
  INTERACTIVE=''
fi

DOCKER_ENV_ARGS=()
for var in \
  GITHUB_TOKEN GITHUB_USER GITHUB_PASSWORD \
  GITLAB_PRIVATE_TOKEN ROSDISTRO_GITLAB_SERVER \
  ROSDISTRO_RETRY_MAX ROSDISTRO_SOURCE_WORKERS ROSDISTRO_HTTP_TIMEOUT \
  ROSDISTRO_HOST_MIN_INTERVAL ROSDISTRO_MAX_CONCURRENT_PER_HOST \
  ROSDISTRO_GITHUB_GRAPHQL ROSDISTRO_GITHUB_GRAPHQL_BATCH_SIZE \
  ROSDISTRO_GITHUB_BLOB_BATCH_THRESHOLD ROSDISTRO_GITHUB_BLOB_BATCH_SIZE \
  ROSDISTRO_GITLAB_GRAPHQL ROSDISTRO_GITLAB_BLOB_BATCH_THRESHOLD \
  ROSDISTRO_GITLAB_BLOB_BATCH_SIZE \
  ROSDISTRO_PROFILE ROSDISTRO_PROFILE_DIR; do
  if [ -n "${!var}" ]; then
    DOCKER_ENV_ARGS+=(-e "$var")
  fi
done

docker run \
  -w /home/`whoami`/rosindex \
  -v $SCRIPT_DIR/..:/home/`whoami`/rosindex:rw \
  "${DOCKER_ENV_ARGS[@]}" \
  --net=host $INTERACTIVE rosindex/rosindex $COMMAND
