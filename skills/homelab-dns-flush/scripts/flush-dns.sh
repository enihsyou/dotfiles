#!/usr/bin/env bash
set -euo pipefail

domain=${1:-}
record_type=${2:-AAAA}
if [[ ! $domain =~ ^[[:alnum:]_][[:alnum:]_.-]*$ || ! $record_type =~ ^(A|AAAA)$ ]]; then
    printf 'Usage: %s DOMAIN [A|AAAA]\n' "$0" >&2
    exit 2
fi

lookup() {
    dig -r +noall +comments +answer "$@" -q "$domain" -t "$record_type" |
        awk -v type="$record_type" '
            /^;; ->>HEADER<<-/ && !/status: (NOERROR|NXDOMAIN),/ {
                print > "/dev/stderr"
                exit 1
            }
            $4 == type { print $5 }
        ' | sort -u
}

public_records=$(lookup @1.1.1.1)
lan_records=$(lookup)
printf '公网 DNS: %s\n局域网 DNS: %s\n' "${public_records:-无记录}" "${lan_records:-无记录}"
if [[ -z $public_records || $public_records == "$lan_records" ]]; then
    exit 0
fi

if [[ -z ${ASUS_USER:-} ]]; then
    read -r -p 'ASUS 用户名: ' ASUS_USER
fi
if [[ -z ${ASUS_PASS:-} ]]; then
    read -rs -p 'ASUS 密码: ' ASUS_PASS
    printf '\n' >&2
fi

router=${ASUS_HOST:-http://www.asusrouter.com}
controller=${MIHOMO_CONTROLLER:-http://192.168.9.1:9990}
auth=$(printf '%s:%s' "$ASUS_USER" "$ASUS_PASS" | base64 | tr -d '\r\n')
unset ASUS_USER ASUS_PASS

cookie=$(
    curl -q --config - --fail --silent --show-error --noproxy '*' --include \
        --referer "${router%/}/Main_Login.asp" \
        "${router%/}/login.cgi" <<EOF |
data = "group_id=&action_mode=&action_script=&action_wait=5&current_page=Main_Login.asp&next_page=index.asp&login_captcha="
data-urlencode = "login_authorization=$auth"
EOF
    awk '/^\r?$/ { body = 1 }
    !body && tolower($0) ~ /^set-cookie:[[:space:]]*asus_token=/ {
        sub(/^[^:]+:[[:space:]]*/, "")
        sub(/[;[:space:]].*$/, "")
        print
    }'
)
if [[ -z $cookie ]]; then
    printf '路由器登录未取得 asus_token\n' >&2
    exit 1
fi

status=$(printf 'cookie = "%s"\n' "$cookie" |
    curl -q --config - --silent --show-error --noproxy '*' --request POST \
        --write-out '\n%{http_code}\n' "${controller%/}/cache/dns/flush" | tail -n 1)
if [[ $status != 204 ]]; then
    printf 'DNS 刷新失败（HTTP %s）\n' "$status" >&2
    exit 1
fi

lan_records=$(lookup)
printf '刷新后的局域网 DNS: %s\n' "${lan_records:-无记录}"
[[ $lan_records == "$public_records" ]]
