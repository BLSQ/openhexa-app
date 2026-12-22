#!/bin/bash
set -e

/usr/bin/entrypoint &
FORGEJO_PID=$!

echo "Waiting for Forgejo to be ready..."
until curl -so /dev/null -w '%{http_code}' http://localhost:3000/api/v1/version 2>/dev/null | grep -qE '200|403'; do
    sleep 1
done
echo "Forgejo is ready."

if ! su-exec git forgejo admin user list --admin 2>/dev/null | grep -q "$GIT_SERVER_ADMIN_USERNAME"; then
    echo "Creating admin user '$GIT_SERVER_ADMIN_USERNAME'..."
    su-exec git forgejo admin user create \
        --admin \
        --username "$GIT_SERVER_ADMIN_USERNAME" \
        --password "$GIT_SERVER_ADMIN_PASSWORD" \
        --email "admin@openhexa.org" \
        --must-change-password=false
    echo "Admin user created."
else
    echo "Admin user '$GIT_SERVER_ADMIN_USERNAME' already exists."
fi

# Non-admin service account the git proxy forwards git traffic as. It is added
# as a write collaborator per repo, so branch protection applies to its pushes.
if ! su-exec git forgejo admin user list 2>/dev/null | grep -q "$GIT_PROXY_USERNAME"; then
    echo "Creating proxy service account '$GIT_PROXY_USERNAME'..."
    su-exec git forgejo admin user create \
        --username "$GIT_PROXY_USERNAME" \
        --password "$GIT_PROXY_PASSWORD" \
        --email "proxy@openhexa.org" \
        --must-change-password=false
    echo "Proxy service account created."
else
    echo "Proxy service account '$GIT_PROXY_USERNAME' already exists."
fi

if [ -z "$GIT_SERVER_ADMIN_TOKEN" ]; then
    cat <<EOF
WARNING: GIT_SERVER_ADMIN_TOKEN is not set, so OpenHEXA authenticates with the admin
password which is less efficient. Create a token once with:

    su-exec git forgejo admin user generate-access-token --raw --username "$GIT_SERVER_ADMIN_USERNAME" --token-name openhexa-app --scopes write:admin,write:organization,write:repository,write:user

then set it as GIT_SERVER_ADMIN_TOKEN for both OpenHEXA and this container, and restart
them. See backend/hexa/git/README.md.
EOF
fi

if [ -z "$GIT_SERVER_READ_TOKEN" ]; then
    cat <<EOF
WARNING: GIT_SERVER_READ_TOKEN is not set, so OpenHEXA reads repositories on behalf of
users with the admin credentials. Create a read-only token once with:

    su-exec git forgejo admin user generate-access-token --raw --username "$GIT_SERVER_ADMIN_USERNAME" --token-name openhexa-app-read --scopes read:repository

then set it as GIT_SERVER_READ_TOKEN for both OpenHEXA and this container, and restart
them. See backend/hexa/git/README.md.
EOF
fi

wait $FORGEJO_PID
