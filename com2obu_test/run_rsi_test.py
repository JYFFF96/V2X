#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run one RSI baseline scenario at a time against a single physical OBU.

Examples:
  python3 run_rsi_test.py --list
  python3 run_rsi_test.py --case hlw --dry-run
  python3 run_rsi_test.py --case hlw --speed 20 --loops 1
  python3 run_rsi_test.py --case ivs --speed 20 --loops 1
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from common import load_json, run_rsi, OBU_HOST, OBU_PORT, RSU_MQTT_HOST, RSU_MQTT_PORT
from fcw_monitor import OBUCapture

CASES = {
    "hlw": {
        "name": "道路湿滑预警",
        "kind": "rte",
        "file": ROOT / "01_hlw" / "hlw.json",
        "reqid": "rsi-baseline-hlw-0001",
        "description": "RTE eventType=408（湿滑）",
    },
    "ivs": {
        "name": "施工标牌提醒",
        "kind": "rts",
        "file": ROOT / "02_ivs" / "ivs.json",
        "reqid": "rsi-baseline-ivs-0001",
        "description": "RTS signType=38（施工）",
    },
}

def show_cases():
    print("可用 RSI 基础测试：")
    for key, item in CASES.items():
        print(f"  {key:6} {item['name']} | {item['description']}")

def main():
    parser = argparse.ArgumentParser(description="单 OBU RSI 单场景测试工具")
    parser.add_argument("--case", choices=sorted(CASES), help="一次只运行一个场景")
    parser.add_argument("--list", action="store_true", help="列出可用场景")
    parser.add_argument("--dry-run", action="store_true", help="只检查配置和 JSON，不连接设备、不发送消息")
    parser.add_argument("--speed", type=float, default=20.0, help="模拟 OBU 速度 km/h，默认 20")
    parser.add_argument("--loops", type=int, default=1, help="沿事件路径运行次数，默认 1")
    args = parser.parse_args()

    if args.list:
        show_cases()
        return 0
    if not args.case:
        parser.error("请指定 --case hlw 或 --case ivs；建议先执行 --list")
    if args.speed <= 0 or args.speed > 120:
        parser.error("--speed 必须在 0 到 120 km/h 之间")
    if args.loops < 1 or args.loops > 10:
        parser.error("--loops 必须在 1 到 10 之间")

    case = CASES[args.case]
    data = load_json(case["file"])
    value = data.get("value", {})
    entries = value.get("rtes") if case["kind"] == "rte" else value.get("rtss")
    if not entries:
        raise RuntimeError(f"{case['file']} 中没有 {case['kind']} 数据")
    entry = entries[0]
    code_key = "eventType" if case["kind"] == "rte" else "signType"
    print("=" * 64)
    print(f"测试场景：{case['name']} ({args.case})")
    print(f"消息类型：{case['kind'].upper()}  {code_key}={entry.get(code_key)}")
    print(f"RSU Broker：{RSU_MQTT_HOST}:{RSU_MQTT_PORT}")
    print(f"OBU Broker：{OBU_HOST}:{OBU_PORT}")
    print(f"模拟速度：{args.speed:g} km/h；路径循环：{args.loops}")
    print(f"测试 JSON：{case['file']}")
    if args.dry_run:
        print("[DRY-RUN] JSON 解析成功；未连接设备、未发送消息。")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    confirm = input("确认当前只有本测试脚本发布 OBU 位置，且允许 RSU 广播该测试事件？输入 YES 开始：")
    if confirm.strip() != "YES":
        print("已取消，未发送消息。")
        return 2

    log_dir = ROOT / "logs"
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    capture = OBUCapture(log_dir / f"{stamp}_{args.case}_obu.jsonl")
    capture.start()
    try:
        time.sleep(1.0)
        run_rsi(case["file"], case["kind"], case["reqid"], args.speed, args.loops)
        time.sleep(3.0)
    finally:
        capture.close()
    print("\n测试结束。请检查 logs 下的 local / event2hmi 原始记录。")
    print("注意：RSU 发布成功、OBU 收到消息、OBU 触发 event2hmi 是三个不同结果。")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
