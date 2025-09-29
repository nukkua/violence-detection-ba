#!/usr/bin/env fish

# Variables con default
set -q BASE_URL; or set BASE_URL "http://localhost:8000"
set -q SAMPLE_WAV; or set SAMPLE_WAV "sample.wav"

function green
    echo -e "\033[32m$argv\033[0m"
end

function red
    echo -e "\033[31m$argv\033[0m"
end

function req
    set name $argv[1]
    set cmd $argv[2..-1]

    eval $cmd
    if test $status -eq 0
        green "✅ $name OK"
    else
        red "❌ $name FAILED"
        exit 1
    end
end

# /health
# just the health endpoint for now

req health "curl --fail -s $BASE_URL/health > /dev/null"

green "🎉 Smoke suite passed with $BASE_URL"
