"""당첨번호 한 회차를 draws.csv 에 추가하거나, 가장 최근 회차를 고친다.

GitHub Actions의 "당첨번호 추가" 양식에서 실행된다. 휴대폰 브라우저로도 쓸 수 있다.
입력이 틀리면 아무것도 바꾸지 않고 이유를 알려 준다.
"""
import datetime as dt
import os
import re
import sys

PATH = os.environ.get("DRAWS_FILE", "draws.csv")


def fail(msg):
    print(f"::error::{msg}")
    print(f"\n[저장 안 함] {msg}")
    sys.exit(1)


def ints(text, label):
    found = re.findall(r"\d+", (text or "").replace(",", ""))
    if not found:
        fail(f"{label}을(를) 입력해 주세요.")
    return [int(x) for x in found]


def last_drawn_round(now_utc):
    kst = now_utc + dt.timedelta(hours=9)
    first = dt.datetime(2002, 12, 7, 20, 35)
    return (kst.replace(tzinfo=None) - first).days // 7 + 1


def main():
    nums = ints(os.environ.get("IN_NUMBERS"), "당첨번호 6개")
    bonus = ints(os.environ.get("IN_BONUS"), "보너스 번호")
    # 당첨금은 쉼표를 넣어 적어도 되므로 숫자만 이어 붙인다.
    prize = int("".join(re.findall(r"\d", os.environ.get("IN_PRIZE") or "")) or -1)
    winners = ints(os.environ.get("IN_WINNERS"), "1등 당첨 게임 수")

    if len(nums) != 6:
        fail(f"당첨번호는 6개여야 해요. 지금 {len(nums)}개예요.")
    if len(bonus) != 1:
        fail("보너스 번호는 1개만 적어 주세요.")
    if len(winners) != 1:
        fail("1등 당첨 게임 수는 숫자 1개만 적어 주세요.")
    bonus, winners = bonus[0], winners[0]
    if any(n < 1 or n > 45 for n in nums + [bonus]):
        fail("번호는 1~45 사이여야 해요.")
    if len(set(nums + [bonus])) != 7:
        fail("당첨번호 6개와 보너스 번호는 서로 달라야 해요.")
    if prize < 0:
        fail("1등 1게임당 당첨금을 입력해 주세요. 1등이 없으면 0을 적어 주세요.")
    if (prize == 0) != (winners == 0):
        fail("1등 당첨금과 1등 당첨 게임 수가 맞지 않아요. 1등이 없으면 둘 다 0이에요.")

    with open(PATH, encoding="utf-8") as f:
        lines = f.read().splitlines()
    rows = {}
    for i, line in enumerate(lines):
        s = line.strip()
        if s and not s.startswith("#"):
            rows[int(s.split(",")[0])] = i
    latest = max(rows)

    want = (os.environ.get("IN_ROUND") or "").strip()
    rnd = int(want) if want.isdigit() else latest + 1
    drawn = last_drawn_round(dt.datetime.now(dt.timezone.utc))
    if rnd > drawn:
        fail(f"제 {rnd}회는 아직 추첨 전이에요. (추첨이 끝난 마지막 회차: 제 {drawn}회)")
    if rnd not in (latest, latest + 1):
        fail(f"제 {latest + 1}회를 추가하거나, 가장 최근인 제 {latest}회만 고칠 수 있어요. 적은 회차: 제 {rnd}회")

    row = ",".join(str(x) for x in [rnd, *sorted(nums), bonus, prize, winners])
    if rnd == latest:
        old = lines[rows[rnd]]
        if old.strip() == row:
            print(f"제 {rnd}회는 이미 같은 내용으로 저장돼 있어요. 바꿀 것이 없어요.")
            return
        lines[rows[rnd]] = row
        print(f"제 {rnd}회를 고쳤어요.\n  전: {old}\n  후: {row}")
    else:
        lines.append(row)
        print(f"제 {rnd}회를 추가했어요: {row}")

    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### 제 {rnd}회 저장 완료\n\n`{row}`\n\n앱에는 몇 분 안에 반영돼요.\n")


if __name__ == "__main__":
    main()
