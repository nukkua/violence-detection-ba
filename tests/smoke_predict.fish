#!/usr/bin/env fish
set -q BASE_URL; or set BASE_URL "http://localhost:8000"
set -q SAMPLE_WAV; or set SAMPLE_WAV "sample.wav"

function green; echo -e "\033[32m$argv\033[0m"; end
function red;   echo -e "\033[31m$argv\033[0m"; end
function section; echo -e "\n\033[36m==> $argv\033[0m"; end
function fail_with
    set msg $argv[1]; set body $argv[2]
    red "❌ $msg"
    if test -n "$body"; echo $body | jq . 2>/dev/null; or echo $body; end
    exit 1
end

# helper curl (BODY + CODE)
function curl_body_code
    set method $argv[1]; set url $argv[2]; set formfile $argv[3]
    set res (curl -s -X $method $url -F "audio=@$formfile;type=audio/wav" -w "\n%{http_code}")
    set lines (string split '\n' -- $res)
    set code $lines[-1]; set body (string join "\n" $lines[1..-2])
    echo $body; echo $code
end

section "PREDICT /predict"
test -f "$SAMPLE_WAV"; or fail_with "No existe $SAMPLE_WAV" ""
set tuple (curl_body_code POST "$BASE_URL/predict" "$SAMPLE_WAV")
set BODY $tuple[1]; set CODE $tuple[2]
test "$CODE" = "200"; or fail_with "predict status $CODE" "$BODY"

set LABEL (echo $BODY | jq -r .label)
set CONF (echo $BODY | jq -r .confidence)
set ALERT_ID (echo $BODY | jq -r .alert_id)
set SENT (echo $BODY | jq -r .sent)

echo "label=$LABEL conf=$CONF alert_id=$ALERT_ID sent=$SENT"

# si creó alerta, confirmamos que exista y (si autosend on) que sent=true
if test "$ALERT_ID" != "null" -a -n "$ALERT_ID"
    set GET_CODE (curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/alerts/$ALERT_ID")
    test "$GET_CODE" = "200"; or fail_with "GET alerta $ALERT_ID => $GET_CODE" ""
    green "✅ alerta creada: $ALERT_ID"
else
    green "ℹ️ sin alerta (label=$LABEL conf=$CONF)"
end

green "🎉 smoke predict OK"
