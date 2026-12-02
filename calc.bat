@echo off
title Calcuterm %1
if "%1"=="" (
    python calc.py default.json
) else (
    python calc.py %1
)
