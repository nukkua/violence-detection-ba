#!/usr/bin/env fish

# Config
set -q BASE_URL; or set BASE_URL "http://localhost:8000"

function green; echo -e "\033[32m$argv\033[0m"; end
function red;   echo -e "\033[31m$argv\033[0m"; end
function section
    echo -e "\n\033[36m==> $argv\033[0m"
end

function must
    set cond $argv[1]
    set msg  $argv[2]
    if test "$cond" != "0"
        red "❌ $msg"
        exit 1
    end
end

# CI único para evitar 409 por unique constraint
set CI_VAL "CI"(date +%s)

# 1) CREATE
section "CREATE /users"
set CREATE_PAYLOAD (jq -n \
  --arg nombre "Smoke Tester" \
  --arg nacido_el "1990-01-01" \
  --arg nacido_en "La Paz" \
  --arg estado_civil "Soltero" \
  --arg profesion "QA" \
  --arg domicilio "Zona Centro" \
  --arg ci $CI_VAL \
  '{nombre:$nombre, nacido_el:$nacido_el, nacido_en:$nacido_en, estado_civil:$estado_civil, profesion:$profesion, domicilio:$domicilio, ci:$ci, genero: "mujer"}'
)

set CREATE_RES (curl --fail -s -X POST "$BASE_URL/users" -H "Content-Type: application/json" -d "$CREATE_PAYLOAD")
set exitcode $status
must $exitcode "CREATE falló"
set USER_ID (echo $CREATE_RES | jq -r .id)
test -n "$USER_ID"; or begin
    red "❌ No se obtuvo id del create"
    echo $CREATE_RES | jq .
    exit 1
end
# sanity checks
set CI_BACK (echo $CREATE_RES | jq -r .ci)
if test "$CI_BACK" != "$CI_VAL"
    red "❌ El CI del create no coincide ($CI_BACK != $CI_VAL)"
    exit 1
end
green "✅ CREATE ok → id=$USER_ID ci=$CI_VAL"

# 2) LIST
section "LIST /users"
curl --fail -s "$BASE_URL/users?limit=5&offset=0" > /dev/null
must $status "LIST falló"
green "✅ LIST ok"

# 3) GET by id
section "GET /users/{id}"
curl --fail -s "$BASE_URL/users/$USER_ID" > /dev/null
must $status "GET por id falló"
green "✅ GET ok"

# 4) PATCH (update parcial)
section "PATCH /users/{id}"
set PATCH_PAYLOAD (jq -n --arg dom "Zona Sopocachi" --arg ec "Casado" '{domicilio:$dom, estado_civil:$ec}')
set PATCH_RES (curl --fail -s -X PATCH "$BASE_URL/users/$USER_ID" -H "Content-Type: application/json" -d "$PATCH_PAYLOAD")
must $status "PATCH falló"
set NEW_ADDR (echo $PATCH_RES | jq -r .domicilio)
set NEW_STATUS (echo $PATCH_RES | jq -r .estado_civil)
if test "$NEW_ADDR" = "Zona Sopocachi" -a "$NEW_STATUS" = "Casado"
    green "✅ PATCH ok (cambios aplicados)"
else
    red "❌ PATCH no reflejó cambios"
    echo $PATCH_RES | jq .
    exit 1
end

# 5) DELETE
section "DELETE /users/{id}"
set DEL_CODE (curl -s -o /dev/null -w "%{http_code}" -X DELETE "$BASE_URL/users/$USER_ID")
if test "$DEL_CODE" = "204"
    green "✅ DELETE ok (204)"
else
    red "❌ DELETE esperó 204 y obtuvo $DEL_CODE"
    exit 1
end

# 6) CONFIRM DELETE → 404
section "GET (post-delete) /users/{id}"
set GET_CODE (curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/users/$USER_ID")
if test "$GET_CODE" = "404"
    green "✅ Confirm delete ok (404)"
else
    red "❌ Post-delete GET debería ser 404, obtuvo $GET_CODE"
    exit 1
end

echo
green "🎉 Smoke CRUD users completado contra $BASE_URL"
