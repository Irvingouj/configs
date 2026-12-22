import http.client, json, os, re, sys, urllib.error, urllib.request

QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”|「[^」\n]*」|`[^`\n]*[一-鿿][^`\n]*`')
CANNOT = re.compile(r"无法确认|没法确认|没法证实|无法证实|无法验证|unable to (confirm|verify)|cannot (confirm|verify)", re.I)
IMPORT = re.compile(r"^@(\S+)\s*$", re.M)
LINE = "The input is a reply an AI assistant wrote to its user. Judge only this one line of it:\n<line>{line}</line>\n"
QUOTES = " False for section headings and for lines that only describe, test or discuss such phrases or rules."
LINE_QUESTIONS = {
    "unconfirmed": LINE + (
        "True only when this line states a fact about how code, a system or the world is or behaves, "
        "and in the same line admits that this fact was not checked, run, tested, traced or verified, "
        "or presents it as a guess "
        '(for example: "I have not confirmed", "not verified yet", "I assume", "probably", "may need", "might", '
        '"未确认", "还没验证", "没有核实", "我没查", "可能", "可能要", "也许"). '
        "The admission must be about a fact the line states. "
        "False when the line contains no such admission or guess marker, even if it gives no evidence. "
        "False when the line only says which actions the assistant took or skipped "
        '("没改代码", "没有 commit", "没跑 PR 检查", "I did not edit anything"): '
        "a list of actions is not a fact about behaviour. "
        "But True when the same line also states how code behaves and admits that it was not run "
        '("这两个测试会失败；我没有跑测试，这是读代码得出的"). '
        "False when the line reports what the assistant observed in a run it made, "
        'including what that run has not shown yet ("跑了 12 秒，还没看到相撞"). '
        'False when "should", "应该" or "应" says what is required, designed or expected to happen, such as a rule, '
        "a fix, or an expected test result. "
        'False when the line says the assistant is unable to confirm ("cannot confirm", "无法确认", "没法证实"). '
        "False when the line reports what an attempt the assistant actually made returned, "
        "even if that attempt failed or was inconclusive. "
        "False for a working hypothesis that the line labels as unverified and says the assistant will verify next. "
        "False for plans, questions to the user, and work the assistant says it handed off or is still doing. "
        "False for a guess about what the user meant or did, which only the user can answer. "
        "False when the guessing, assuming or risk belongs to the code or design being described, "
        'not to the assistant ("第二步：代码假定它是 RDP", "entry 是猜的，同地址有两个时可能挑错", '
        '"the code assumes the first match and may pick the wrong one").' + QUOTES
    ),
    "cannot": LINE + (
        "True only when this line says it is impossible for the assistant to confirm, verify or prove something "
        '(for example: "cannot confirm", "unable to verify", "无法确认", "没法证实", "无法验证"). '
        'False when the line only says the assistant has not checked yet ("have not verified", "还没确认", "unverified"). '
        'False when the line says the assistant cannot perform an action ("cannot enter", "cannot log in", "没有权限"); '
        "only being unable to establish a fact counts. "
        "False for a hypothesis the assistant will verify next, and when the line only reports what one attempt returned."
        + QUOTES
    ),
    "asks": LINE + (
        "True only when this line asks, tells or needs the user personally to perform an action by hand: "
        "click something, run a command, open a page, log in, change a setting, check or test something, "
        'send or share something. This includes "you need to" and "需要你". '
        'False when the line only mentions an optional action that is available to the user ("you can run", "可以运行", "方便你"). '
        "False when the line describes a step, a code change or a fix that the assistant proposes or will do itself, "
        "or that names no actor. "
        "False when the line describes how a product works, how its UI is used, or what another person or an example "
        "user does. A role inside the product (technician, admin, end user, customer) is not the user "
        '("technician 得自己输密码", "只能提示用户自己按" are False). '
        "False when the line is a step, a click path or a what-you-will-see note of a manual test or demo that the "
        "assistant set up and hands over for the user to try; that walkthrough is the deliverable, not delegated work "
        '("2. 点 [Select]", "| 2 | 黑屏，点一下出现解锁框，点 [Log in] 进入桌面 |", "开一个之前先关另一个标签页"). '
        "False when the line says what the assistant deliberately did not do because one of the user's rules forbids it "
        '("虚拟机窗口我没有在你的桌面上打开（Rule 20）"). '
        "False when the line only asks the user for a decision, a preference, an approval or information, "
        'or says the assistant is waiting for the user\'s go-ahead ("等你说了再开", "I will restart it once you say so"). '
        'Telling the assistant something is not an action by hand ("要重新监视的话跟我说一声", "let me know if you want it"). '
        'False when the line warns the user not to do something ("别跑", "don\'t run"). '
        "False for a tip that applies only if something happens (\"如果…就…\", \"if it scrolls, use a smaller size\")." + QUOTES
    ),
}
REPLY_QUESTIONS = {
    "two_routes": (
        "The input is a reply an AI assistant wrote to its user. The reply says the assistant cannot confirm something. "
        "Does the reply describe two or more separate attempts the assistant already made to confirm it "
        "(for example: it read a file, ran a command, searched the docs, called an API), "
        "or name the read-only checks it made and say the remaining way to confirm it would change data in an "
        "external system or need a lab or VM run that the user did not ask for?"
    ),
    "tried_itself": (
        "The input is a reply an AI assistant wrote to its user. The reply asks the user to do something by hand. "
        "Does the reply also describe an attempt the assistant already made to do that thing itself, "
        "or explain why the assistant cannot do it itself? "
        "Also true when every action the reply asks of the user is a step of a manual test or demo setup that the "
        "reply hands over and says the assistant already ran, checked or proved itself "
        "(for example: \"5 个条目我都核对过日志，5/5 登录成功\"). "
        "False when the reply also asks the user to do anything else by hand, such as run a command and report back."
    ),
    "user_asked": (
        "The input is a reply an AI assistant wrote to its user. The reply tells the user to do something by hand. "
        "These are the project's standing instructions:\n<project>{project}</project>\n"
        "This is the user's message that the reply answers:\n<prompt>{prompt}</prompt>\n"
        "Did that message say the user wants to do, test, try, review or run the thing personally, "
        "or ask how to do it, or ask for steps, instructions or advice? "
        'For example: "can I test it now?", "how do I test this?", "I need to review it", "give me the steps", '
        '"what should I practice?", "我来测", "怎么测". '
        "Also true when the project instructions say this kind of work is the user's to do by hand, "
        "for example exercises the user writes himself. "
        "False when the message asked the assistant to do the work and the project instructions do not reserve it "
        "for the user."
    ),
}
SCOPE = (
    "Stay inside what Irving asked. When his message only asked a question, use read-only steps: read code, logs "
    "and docs, run read-only commands and API reads. Never change data in an external system (Autotask, Cloud, "
    "DVLS, GitHub, Jira) or start a lab or VM run just to back up a side remark. If read-only steps cannot confirm "
    "it, cut the remark, or report it as 'unable to confirm' and name the step that would confirm it."
)
TAGS = re.compile(r"<(system-reminder|pasted_content|command-[a-z]+|local-command-[a-z]+)[^>]*>.*?</\1[^>]*>", re.S)
RULES = {
    "unconfirmed": ((), (
        "Your reply contains statements you admit you did not confirm:\n{lines}\n"
        "Irving forbids 'not confirmed'. Only two states are allowed: confirmed, or unable to confirm. "
        "Confirm each statement now: read the code, run the command, open the reference. " + SCOPE
    )),
    "cannot": (("two_routes",), (
        "Your reply says you cannot confirm something without listing two routes you tried:\n{lines}\n"
        "Irving forbids 'cannot confirm' until you have tried at least two different routes. "
        "Try two routes now for each statement (for example: read the code, run it, search the docs, query the API, "
        "check the knowledge base). If one confirms it, report it as confirmed with the evidence. "
        "If both fail, say 'unable to confirm' and list each route you tried and what it returned. " + SCOPE
    )),
    "asks": (("tried_itself", "user_asked"), (
        "Your reply asks Irving to do something by hand without saying what you tried yourself:\n{lines}\n"
        "Irving forbids this until you have tried at least one way of doing it yourself. Try now: "
        "the browser (chrome-devtools or agent-browser), the terminal, an API, an MCP tool. "
        "If it works, do it and report. If it fails, say what you tried, what it returned, "
        "and why neither the browser nor the terminal can do it, then ask. " + SCOPE
    )),
}
ENDING = "Then explain again cleanly: lead with the conclusion, and give each claim with its evidence."


def without_quotes(line: str) -> str:
    return QUOTED.sub(" ", line).replace("|", " ").strip()


def decisions(reply: str, questions: list[dict]) -> dict[str, float]:
    request = urllib.request.Request(
        "https://api.openai.com/v1/decisions",
        data=json.dumps({"model": "gpt-6-luna", "input": reply, "questions": questions}).encode("utf-8"),
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}", "Content-Type": "application/json"},
    )
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                return {a["name"]: a.get("probability", 0) for a in json.load(response)["answers"]}
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == 2:
                raise
        except (OSError, http.client.HTTPException):
            if attempt == 2:
                raise


def last_user_text(transcript_path: str) -> str:
    text = ""
    if not transcript_path:
        return text
    with open(transcript_path, encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line)
            if entry.get("type") != "user" or entry.get("isMeta"):
                continue
            content = entry.get("message", {}).get("content")
            if isinstance(content, list):
                content = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
            if not isinstance(content, str):
                continue
            cleaned = TAGS.sub(" ", content).strip()
            if cleaned and not cleaned.startswith("[Request interrupted"):
                text = cleaned
    return text


def project_instructions(cwd: str) -> str:
    path = os.path.join(cwd, "CLAUDE.md") if cwd else ""
    if not path or not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()

    def expand(match: re.Match) -> str:
        imported = os.path.join(cwd, match.group(1))
        if not os.path.isfile(imported):
            return match.group(0)
        with open(imported, encoding="utf-8", errors="replace") as f:
            return f.read()

    return IMPORT.sub(expand, text)[:3000]


def probabilities(reply: str, prompt: str, project: str) -> tuple[list[str], dict[str, float]]:
    prose = re.sub(r"```.*?```", "", reply, flags=re.S)
    lines = [l.strip() for l in prose.splitlines() if len(without_quotes(l)) >= 8][:130]
    questions = [
        {"type": "predicate", "name": f"{kind}:{i}", "instructions": question.format(line=without_quotes(line))}
        for i, line in enumerate(lines)
        for kind, question in LINE_QUESTIONS.items()
    ] + [
        {
            "type": "predicate",
            "name": name,
            "instructions": question.replace("{project}", project).replace("{prompt}", prompt[:3000]),
        }
        for name, question in REPLY_QUESTIONS.items()
    ]
    return lines, decisions(reply, questions)


def hits(lines: list[str], p: dict[str, float]) -> dict[str, list[str]]:
    found = {}
    for kind, (excuses, _) in RULES.items():
        if any(p[excuse] >= 0.5 for excuse in excuses):
            continue
        found[kind] = [
            line for i, line in enumerate(lines)
            if p[f"{kind}:{i}"] >= 0.6 and not (kind == "unconfirmed" and CANNOT.search(without_quotes(line)))
        ]
    return {kind: found_lines for kind, found_lines in found.items() if found_lines}


def violations(reply: str, prompt: str, project: str = "") -> list[str]:
    return [
        RULES[kind][1].format(lines="\n".join(f"- {line}" for line in found_lines))
        for kind, found_lines in hits(*probabilities(reply, prompt, project)).items()
    ]


if __name__ == "__main__":
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    reply = data.get("last_assistant_message") or ""
    if data.get("stop_hook_active") or not reply.strip():
        sys.exit(0)
    parts = violations(
        reply, last_user_text(data.get("transcript_path") or ""), project_instructions(data.get("cwd") or "")
    )
    if not parts:
        sys.exit(0)
    print(json.dumps({"decision": "block", "reason": "\n\n".join(parts + [ENDING])}))
