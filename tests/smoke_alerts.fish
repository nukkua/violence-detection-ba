#!/usr/bin/env fish

# Config
set -q BASE_URL; or set BASE_URL "http://localhost:8000"
set RUN_TAG (date +%s)
set MSG "ALERT_SMOKE [$RUN_TAG]"
set LAT -16.5
set LON -68.15
set CONF 0.87

function green; echo -e "\033[32m$argv\033[0m"; end
function red;   echo -e "\033[31m$argv\033[0m"; end
function section; echo -e "\n\033[36m==> $argv\033[0m"; end

function fail_with
    set msg $argv[1]
    set body $argv[2]
    red "❌ $msg"
    if test -n "$body"
        echo "---- body ----"
        echo $body | jq . 2>/dev/null; or echo $body
        echo "--------------"
    end
    exit 1
end

# helper: curl que devuelve BODY y CODE separados correctamente (fish-friendly)
function curl_body_code
    # uso: curl_body_code METHOD URL [JSON]
    set method $argv[1]
    set url $argv[2]
    set data $argv[3]

    if test -n "$data"
        set res (curl -s -X $method $url -H "Content-Type: application/json" -d "$data" -w "\n%{http_code}")
    else
        set res (curl -s -X $method $url -w "\n%{http_code}")
    end
    set lines (string split '\n' -- $res)
    set code $lines[-1]
    set body (string join "\n" $lines[1..-2])
    echo $body
    echo $code
end

# 1) CREATE
section "CREATE /alerts"
set CREATE_PAYLOAD (string join '' '{
  "user_id": null,
  "message": "'$MSG'",
  "confidence": '$CONF',
  "lat": '$LAT',
  "lon": '$LON'
}')
set tuple (curl_body_code POST "$BASE_URL/alerts" "$CREATE_PAYLOAD")
set CREATE_BODY $tuple[1]
set CREATE_CODE $tuple[2]
test "$CREATE_CODE" = "201"; or fail_with "CREATE falló (code $CREATE_CODE)" "$CREATE_BODY"
set ALERT_ID (echo $CREATE_BODY | jq -r .id)
test -n "$ALERT_ID"; or fail_with "CREATE sin id" "$CREATE_BODY"
green "✅ CREATE ok → id=$ALERT_ID"

# 2) LIST
section "LIST /alerts"
set LIST_CODE (curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/alerts?limit=5&offset=0")
test "$LIST_CODE" = "200"; or fail_with "LIST falló (code $LIST_CODE)" ""
green "✅ LIST ok"

# 3) GET by id
section "GET /alerts/{id}"
set GET_CODE (curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/alerts/$ALERT_ID")
test "$GET_CODE" = "200"; or fail_with "GET por id falló (code $GET_CODE)" ""
green "✅ GET ok"

# 4) SEND (real o stub según tu backend)
section "POST /alerts/{id}/send"
set tuple (curl_body_code POST "$BASE_URL/alerts/$ALERT_ID/send")
set SEND_BODY $tuple[1]
set SEND_CODE $tuple[2]
test "$SEND_CODE" = "200"; or fail_with "SEND falló (code $SEND_CODE)" "$SEND_BODY"
set SENT (echo $SEND_BODY | jq -r .sent)
test "$SENT" = "true"; or fail_with "SEND no marcó sent=true" "$SEND_BODY"
green "✅ SEND ok (sent=true)"

# 5) DELETE (asegúrate de tener este endpoint en el router)
section "DELETE /alerts/{id}"
set DEL_CODE (curl -s -o /dev/null -w "%{http_code}" -X DELETE "$BASE_URL/alerts/$ALERT_ID")
test "$DEL_CODE" = "204"; or fail_with "DELETE esperaba 204 y obtuvo $DEL_CODE" ""
green "✅ DELETE ok (204)"

# 6) Confirm delete → 404
section "GET (post-delete) /alerts/{id}"
set GET2_CODE (curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/alerts/$ALERT_ID")
test "$GET2_CODE" = "404"; or fail_with "Post-delete GET debería ser 404, obtuvo $GET2_CODE" ""
green "✅ Confirm delete ok"

echo
green "🎉 Smoke ALERTS completado contra $BASE_URL"
