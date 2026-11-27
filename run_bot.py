#!/usr/bin/env python3
# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Entry point: BOT_TOKEN=... python3 run_bot.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bot.app import main
main()
