"""Synthetic tasks in an isolated, disposable store. No agent is contacted."""
from datetime import datetime, timedelta
from engine import Engine, encode


def sample(root, language):
    app = Engine(root, demo=True, language=language)
    zh = language == "zh-CN"
    def pick(a, b):
        return a if zh else b

    def add(key, project, original, prompt, answer="", *, question="", mode="discuss",
            receipt="", review="", files=None, parent="", status="completed"):
        files = files or []
        start = datetime(2026, 5, 18, 9, 0) + timedelta(minutes=7 * key)
        steps = ["queued", "connecting", "thread", "turn", "working"]
        if status != "running":
            steps.append(status)
        if receipt:
            steps.append(receipt)
        events = [dict(at=str(start + timedelta(seconds=t)), code=step, detail="")
                  for step, t in zip(steps, [0, 1, 2, 3, 5, 11, 18])]
        task_id = f"demo{key:03}"
        req = dict(id=task_id, original=original, prompt=prompt, mode=mode, project=project,
                   parent=parent, revision=False, files=[], origin="phone")
        meta = dict(created=events[0]["at"], updated=events[-1]["at"], detail="", events=events,
                    answer=answer, question=question, files=app._deliver(task_id, files),
                    revisions=0, receipt=receipt, review=review)
        with app.db:
            app.db.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?)",
                           (task_id, project, status, encode(req), encode(meta), encode(files)))

    books = pick("社区图书角", "Library corner")
    market = pick("周末市集", "Weekend market")
    studio = pick("工作室简报", "Studio notes")
    add(0, studio, pick("给简报写一句开头，语气轻松一点。", "Write a friendly opening sentence for the newsletter."),
        pick("用一句话欢迎读者，直接给出成稿，不生成文件。", "Welcome readers in one sentence as text only."),
        pick("欢迎回来，一起看看这周工作室的新鲜事。", "Welcome back! Here’s what’s new in the studio this week."),
        mode="task", receipt="accepted", review=pick("已核对文字。", "Text checked."))
    add(1, market, pick("写个摊主到场清单，留着下次用。", "Make a vendor checklist we can reuse."),
        pick("用三步概括签到和布展。", "Summarize check-in and setup in three steps."),
        pick("摊主清单包含签到、布展和离场。", "The checklist covers arrival, setup and departure."),
        mode="task", receipt="accepted", review=pick("三项均已核对。", "All three items checked."),
        files=[dict(name=pick("布展清单.md", "Setup.md"), content=pick(
            "# 布展清单\n\n- [ ] 确认摊位号\n- [ ] 摆放价签\n- [ ] 归还桌椅\n",
            "# Vendor checklist\n\n- [ ] Confirm booth number\n- [ ] Place price tags\n- [ ] Return tables\n"))])
    add(2, studio, pick("这个月的简报太长了，帮我看看。", "Our update is too long. Can you review it?"),
        pick("找出重复信息，原件不改。", "Identify repetition without editing the draft."),
        question=pick("请提供简报正文。", "Could you share the draft?"), status="question", mode="review")
    add(3, books, pick("图书角到了一批书，该怎么核？", "How should we check the new books?"),
        pick("给出简短核对方法，不生成文件。", "Suggest a check without creating a file."),
        pick("按类别对照订购和实收数量，逐项计算差额。", "Compare ordered and received quantities by category."),
        receipt="read")
    add(4, market, pick("帮我看看报名通知有没有漏项。", "Check our vendor announcement for omissions."),
        pick("核对通知中的日期、地点和报名方式。", "Check the date, venue and registration instructions."),
        status="running", mode="review")
    add(5, books, pick("绘本订了 24 本，到了 21 本。科普书 18 本全到了。帮我做个表。",
                         "We ordered 24 picture books and got 21. All 18 science books arrived. Make a table."),
        pick("生成 CSV，列出每类的订购数、实收数、缺额和总计。保留原记录。",
             "Create a CSV with ordered, received and missing counts by category. Include totals. Keep the original."),
        pick("共订购 42 本，实收 39 本。缺少的 3 本都是绘本。", "39 of 42 arrived. All 3 missing books are picture books."),
        mode="task", parent="demo003", receipt="accepted",
        review=pick("已逐行核对，分类和合计相符。", "Checked both rows and the totals."),
        files=[dict(name=pick("到书核对.csv", "Book-check.csv"), content=pick(
            "类别,订购,实收,缺额\n绘本,24,21,3\n科普,18,18,0\n合计,42,39,3\n",
            "Category,Ordered,Received,Missing\nPicture books,24,21,3\nScience,18,18,0\nTotal,42,39,3\n"))])
    return app
