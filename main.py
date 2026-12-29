# -*- coding: utf-8 -*-
"""همراه زبان - پلنر حرفه‌ای یادگیری زبان برای اندروید (Kivy)"""

import os
import sqlite3
from datetime import date, datetime, timedelta

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.progressbar import ProgressBar
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.graphics import Color, RoundedRectangle

try:
    import jdatetime
except Exception:
    jdatetime = None

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def fa(text):
        text = str(text)
        try:
            return get_display(arabic_reshaper.reshape(text))
        except Exception:
            return text
except Exception:
    def fa(text):
        return str(text)


BG = (0.955, 0.969, 0.992, 1)
NAVY = (0.10, 0.16, 0.27, 1)
BLUE = (0.18, 0.36, 0.72, 1)
PALE = (0.90, 0.93, 0.99, 1)
WHITE = (1, 1, 1, 1)
MUTED = (0.40, 0.46, 0.56, 1)
GREEN = (0.12, 0.55, 0.39, 1)
RED = (0.72, 0.22, 0.27, 1)


def today_iso():
    return date.today().isoformat()


def jalali_today():
    if jdatetime:
        return jdatetime.date.today().strftime("%Y/%m/%d")
    return date.today().strftime("%Y/%m/%d")


def rounded_bg(widget, color=WHITE, radius=14):
    with widget.canvas.before:
        Color(*color)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])
    widget.bind(pos=lambda *_: setattr(rect, "pos", widget.pos),
                size=lambda *_: setattr(rect, "size", widget.size))
    return widget


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY, day TEXT, time TEXT, category TEXT,
            title TEXT, minutes INTEGER, done INTEGER DEFAULT 0)""")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS words(
            id INTEGER PRIMARY KEY, word TEXT, meaning TEXT, example TEXT,
            level TEXT, due TEXT, interval INTEGER DEFAULT 0,
            repetitions INTEGER DEFAULT 0)""")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS goals(
            id INTEGER PRIMARY KEY, title TEXT, target INTEGER,
            current INTEGER DEFAULT 0, unit TEXT)""")
        self.conn.execute("""CREATE TABLE IF NOT EXISTS sessions(
            id INTEGER PRIMARY KEY, day TEXT, minutes INTEGER, note TEXT)""")
        self.conn.commit()

    def rows(self, sql, args=()):
        return self.conn.execute(sql, args).fetchall()

    def run(self, sql, args=()):
        cur = self.conn.execute(sql, args)
        self.conn.commit()
        return cur


class Txt(Label):
    def __init__(self, text="", size=14, color=NAVY, **kwargs):
        super().__init__(text=fa(text), font_size=dp(size), color=color,
                         halign="right", valign="middle", **kwargs)
        self.bind(size=self._fit)
    def _fit(self, *_):
        self.text_size = (self.width, None)


class Action(Button):
    def __init__(self, text, callback=None, primary=True, **kwargs):
        super().__init__(text=fa(text), font_size=dp(13), bold=True,
                         color=WHITE if primary else BLUE,
                         background_normal="", background_down="",
                         background_color=BLUE if primary else PALE,
                         size_hint_y=None, height=dp(44), **kwargs)
        if callback:
            self.bind(on_release=callback)


class Field(TextInput):
    def __init__(self, hint, **kwargs):
        super().__init__(hint_text=fa(hint), multiline=False, font_size=dp(14),
                         size_hint_y=None, height=dp(44), padding=[dp(12), dp(10)],
                         background_normal="", background_active="",
                         background_color=WHITE, foreground_color=NAVY,
                         cursor_color=BLUE, **kwargs)


class LanguagePlanner(App):
    title = "همراه زبان"

    def build(self):
        Window.clearcolor = BG
        self.db = Store(os.path.join(self.user_data_dir, "language_planner.db"))
        self.focus_seconds = 25 * 60
        self.focus_event = None
        self.focus_running = False

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        header = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(8))
        brand = BoxLayout(orientation="vertical")
        brand.add_widget(Txt("همراه زبان", 23, BLUE, size_hint_y=0.62))
        brand.add_widget(Txt("برنامه‌ریز شخصی یادگیری زبان", 10, MUTED, size_hint_y=0.38))
        header.add_widget(brand)
        header.add_widget(Txt(jalali_today(), 12, BLUE, size_hint_x=0.36))
        root.add_widget(header)

        self.sm = ScreenManager()
        for name, builder in [
            ("home", self.dashboard_screen), ("plan", self.plan_screen),
            ("words", self.words_screen), ("goals", self.goals_screen),
            ("focus", self.focus_screen)
        ]:
            screen = Screen(name=name)
            screen.add_widget(builder())
            self.sm.add_widget(screen)
        root.add_widget(self.sm)

        nav = GridLayout(cols=5, size_hint_y=None, height=dp(58), spacing=dp(5))
        for title, name in [("خانه","home"),("برنامه","plan"),("لغات","words"),
                            ("هدف‌ها","goals"),("تمرکز","focus")]:
            b = Action(title, primary=False)
            b.bind(on_release=lambda _b, n=name: self.go(n))
            nav.add_widget(b)
        root.add_widget(nav)
        return root

    def go(self, name):
        self.sm.current = name
        self.refresh_current()

    def refresh_current(self):
        name = self.sm.current
        # Rebuild the screen to keep all lists and statistics current.
        builders = {"home": self.dashboard_screen, "plan": self.plan_screen,
                    "words": self.words_screen, "goals": self.goals_screen,
                    "focus": self.focus_screen}
        old = self.sm.get_screen(name)
        old.clear_widgets()
        old.add_widget(builders[name]())

    def page(self, title):
        outer = BoxLayout(orientation="vertical", spacing=dp(10))
        outer.add_widget(Txt(title, 19, NAVY, size_hint_y=None, height=dp(38)))
        scroll = ScrollView(do_scroll_x=False)
        content = BoxLayout(orientation="vertical", spacing=dp(10),
                            size_hint_y=None, padding=[dp(2), dp(2)])
        content.bind(minimum_height=content.setter("height"))
        scroll.add_widget(content)
        outer.add_widget(scroll)
        return outer, content

    def panel(self, parent, children, padding=12):
        box = BoxLayout(orientation="vertical", spacing=dp(8),
                        size_hint_y=None, padding=dp(padding))
        box.bind(minimum_height=box.setter("height"))
        rounded_bg(box, WHITE)
        for child in children:
            box.add_widget(child)
        parent.add_widget(box)
        return box

    def notice(self, message):
        Popup(title=fa("پیام"), content=Txt(message, 14),
              size_hint=(0.86, 0.28)).open()

    def dashboard_screen(self):
        outer, content = self.page("نمای کلی")
        day = today_iso()
        tasks = self.db.rows("SELECT COUNT(*),COALESCE(SUM(done),0),COALESCE(SUM(CASE WHEN done=1 THEN minutes ELSE 0 END),0) FROM tasks WHERE day=?", (day,))[0]
        words = self.db.rows("SELECT COUNT(*) FROM words")[0][0]
        sessions = self.db.rows("SELECT COALESCE(SUM(minutes),0) FROM sessions WHERE day=?", (day,))[0][0]
        total, done, done_minutes = tasks
        stats = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(150))
        for title, value in [("فعالیت امروز", total), ("انجام‌شده", done),
                             ("واژگان ثبت‌شده", words), ("مطالعه امروز", f"{sessions} دقیقه")]:
            card = BoxLayout(orientation="vertical", padding=dp(10))
            rounded_bg(card, PALE)
            card.add_widget(Txt(title, 12, MUTED))
            card.add_widget(Txt(str(value), 22, BLUE))
            stats.add_widget(card)
        content.add_widget(stats)
        pct = int(done * 100 / total) if total else 0
        self.panel(content, [Txt(f"پیشرفت برنامه امروز: {pct}٪", 14, BLUE),
                             ProgressBar(max=100, value=pct, size_hint_y=None, height=dp(14))])
        self.panel(content, [Txt("فعالیت‌های امروز", 15, NAVY)])
        rows = self.db.rows("SELECT id,time,category,title,minutes,done FROM tasks WHERE day=? ORDER BY time", (day,))
        if not rows:
            content.add_widget(Txt("هنوز فعالیتی برای امروز ثبت نکرده‌ای.", 13, MUTED, size_hint_y=None, height=dp(42)))
        for tid, tm, cat, title, mins, done_flag in rows:
            line = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(6))
            info = BoxLayout(orientation="vertical")
            info.add_widget(Txt(f"{tm}  |  {cat}", 11, BLUE))
            info.add_widget(Txt(title, 13))
            line.add_widget(info)
            line.add_widget(Txt("✓" if done_flag else f"{mins}د", 13, GREEN if done_flag else MUTED, size_hint_x=.18))
            content.add_widget(line)
        return outer

    def plan_screen(self):
        outer, content = self.page("برنامه‌ریزی روزانه")
        date_field = Field("تاریخ میلادی YYYY-MM-DD (مثلاً 2026-12-28)")
        date_field.text = today_iso()
        time_field = Field("ساعت (مثلاً 18:30)")
        time_field.text = "18:00"
        category = Spinner(text=fa("لغت"), values=[fa(x) for x in ["لغت","گرامر","مکالمه","شنیداری","خواندن","نوشتن","مرور"]],
                           size_hint_y=None, height=dp(44))
        title = Field("شرح فعالیت")
        minutes = Field("مدت به دقیقه")
        minutes.text = "30"
        def add_task(*_):
            try:
                datetime.strptime(date_field.text.strip(), "%Y-%m-%d")
                datetime.strptime(time_field.text.strip(), "%H:%M")
                mins = max(1, int(minutes.text))
                if not title.text.strip():
                    raise ValueError()
                self.db.run("INSERT INTO tasks(day,time,category,title,minutes) VALUES(?,?,?,?,?)",
                            (date_field.text.strip(), time_field.text.strip(), category.text, title.text.strip(), mins))
                title.text = ""
                self.notice("فعالیت با موفقیت ثبت شد.")
                self.refresh_current()
            except Exception:
                self.notice("تاریخ، ساعت، مدت و شرح فعالیت را درست وارد کن.")
        self.panel(content, [Txt("افزودن فعالیت جدید", 15, BLUE), date_field, time_field,
                             category, title, minutes, Action("ثبت فعالیت", add_task)])
        self.panel(content, [Txt("فعالیت‌های ثبت‌شده", 15)])
        rows = self.db.rows("SELECT id,day,time,category,title,minutes,done FROM tasks ORDER BY day DESC,time")
        if not rows:
            content.add_widget(Txt("هنوز برنامه‌ای ثبت نشده است.", 13, MUTED, size_hint_y=None, height=dp(40)))
        for tid, day, tm, cat, task, mins, done in rows:
            row = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(94), spacing=dp(4))
            row.add_widget(Txt(f"{day}  |  {tm}  |  {cat}", 11, BLUE))
            row.add_widget(Txt(f"{task}  ({mins} دقیقه)", 13))
            actions = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            actions.add_widget(Action("انجام شد" if not done else "برگرداندن", lambda _b, i=tid: self.toggle_task(i), primary=False))
            actions.add_widget(Action("حذف", lambda _b, i=tid: self.delete_task(i), primary=False))
            row.add_widget(actions)
            content.add_widget(row)
        return outer

    def toggle_task(self, tid):
        self.db.run("UPDATE tasks SET done=1-done WHERE id=?", (tid,))
        self.refresh_current()

    def delete_task(self, tid):
        self.db.run("DELETE FROM tasks WHERE id=?", (tid,))
        self.refresh_current()

    def words_screen(self):
        outer, content = self.page("دفتر واژگان و مرور هوشمند")
        word = Field("واژه یا عبارت")
        meaning = Field("معنی فارسی")
        example = Field("جمله نمونه (اختیاری)")
        level = Spinner(text=fa("مبتدی"), values=[fa(x) for x in ["مبتدی","متوسط","پیشرفته"]],
                        size_hint_y=None, height=dp(44))
        def add_word(*_):
            if not word.text.strip() or not meaning.text.strip():
                self.notice("واژه و معنی را وارد کن.")
                return
            self.db.run("INSERT INTO words(word,meaning,example,level,due) VALUES(?,?,?,?,?)",
                        (word.text.strip(), meaning.text.strip(), example.text.strip(), level.text, today_iso()))
            word.text = ""; meaning.text = ""; example.text = ""
            self.refresh_current()
        self.panel(content, [Txt("افزودن واژه", 15, BLUE), word, meaning, example, level, Action("ذخیره واژه", add_word)])
        due = self.db.rows("SELECT id,word,meaning,example,level,interval,repetitions FROM words WHERE due<=? ORDER BY due", (today_iso(),))
        all_words = self.db.rows("SELECT COUNT(*) FROM words")[0][0]
        self.panel(content, [Txt(f"مرور امروز: {len(due)} واژه از {all_words} واژه", 14, BLUE)])
        if not due:
            content.add_widget(Txt("واژه‌ای برای مرور امروز نداری. عالیه!", 13, GREEN, size_hint_y=None, height=dp(42)))
        for wid, w, m, ex, lvl, interval, reps in due:
            card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5), padding=dp(10))
            card.bind(minimum_height=card.setter("height"))
            rounded_bg(card, WHITE)
            card.add_widget(Txt(w, 17, BLUE))
            card.add_widget(Txt(m, 14))
            if ex:
                card.add_widget(Txt("مثال: " + ex, 11, MUTED))
            card.add_widget(Txt(f"سطح: {lvl}  |  مرور قبلی: {reps} بار", 10, MUTED))
            buttons = GridLayout(cols=3, size_hint_y=None, height=dp(40), spacing=dp(5))
            for label, days in [("سخت", 1), ("خوب", max(2, interval * 2)), ("آسان", max(4, interval * 3))]:
                buttons.add_widget(Action(label, lambda _b, i=wid, d=days: self.review_word(i, d), primary=(label=="خوب")))
            card.add_widget(buttons)
            content.add_widget(card)
        self.panel(content, [Txt("همه واژه‌ها", 15)])
        for wid, w, m, ex, lvl, due_date, interval, reps in self.db.rows("SELECT id,word,meaning,example,level,due,interval,repetitions FROM words ORDER BY id DESC"):
            line = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(62))
            line.add_widget(Txt(f"{w} — {m}", 13))
            line.add_widget(Txt(f"سطح {lvl} | مرور بعدی: {due_date}", 10, MUTED))
            content.add_widget(line)
        return outer

    def review_word(self, wid, days):
        due = (date.today() + timedelta(days=days)).isoformat()
        self.db.run("UPDATE words SET interval=?,repetitions=repetitions+1,due=? WHERE id=?", (days, due, wid))
        self.refresh_current()

    def goals_screen(self):
        outer, content = self.page("هدف‌های یادگیری")
        title = Field("مثلاً: یادگیری ۳۰۰ واژه")
        target = Field("مقدار هدف (عدد)")
        target.text = "300"
        unit = Spinner(text=fa("واژه"), values=[fa(x) for x in ["واژه","دقیقه","جلسه","صفحه"]],
                       size_hint_y=None, height=dp(44))
        def add_goal(*_):
            try:
                n = int(target.text)
                if n <= 0 or not title.text.strip():
                    raise ValueError()
                self.db.run("INSERT INTO goals(title,target,unit) VALUES(?,?,?)", (title.text.strip(), n, unit.text))
                self.refresh_current()
            except Exception:
                self.notice("عنوان و مقدار عددی معتبر وارد کن.")
        self.panel(content, [Txt("تعریف هدف جدید", 15, BLUE), title, target, unit, Action("افزودن هدف", add_goal)])
        rows = self.db.rows("SELECT id,title,target,current,unit FROM goals ORDER BY id DESC")
        if not rows:
            content.add_widget(Txt("هنوز هدفی تعریف نکرده‌ای.", 13, MUTED, size_hint_y=None, height=dp(40)))
        for gid, name, target_n, current, unit_name in rows:
            pct = min(100, int(current * 100 / target_n))
            card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(112), padding=dp(10), spacing=dp(5))
            rounded_bg(card, WHITE)
            card.add_widget(Txt(name, 14, NAVY))
            card.add_widget(Txt(f"{current} از {target_n} {unit_name}  |  {pct}٪", 11, BLUE))
            card.add_widget(ProgressBar(max=100, value=pct, size_hint_y=None, height=dp(12)))
            actions = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
            actions.add_widget(Action("+۱", lambda _b, i=gid: self.update_goal(i, 1), primary=False))
            actions.add_widget(Action("+۱۰", lambda _b, i=gid: self.update_goal(i, 10), primary=False))
            actions.add_widget(Action("حذف", lambda _b, i=gid: self.delete_goal(i), primary=False))
            card.add_widget(actions)
            content.add_widget(card)
        return outer

    def update_goal(self, gid, amount):
        self.db.run("UPDATE goals SET current=current+? WHERE id=?", (amount, gid))
        self.refresh_current()

    def delete_goal(self, gid):
        self.db.run("DELETE FROM goals WHERE id=?", (gid,))
        self.refresh_current()

    def focus_screen(self):
        outer, content = self.page("تمرکز و ثبت زمان مطالعه")
        self.timer_label = Txt(self.format_time(self.focus_seconds), 42, BLUE, size_hint_y=None, height=dp(100))
        self.panel(content, [Txt("تایمر پومودورو", 16, NAVY), self.timer_label,
                             Action("شروع / توقف", self.toggle_focus),
                             Action("بازنشانی ۲۵ دقیقه‌ای", self.reset_focus, primary=False)])
        note = Field("موضوع مطالعه (اختیاری)")
        self.panel(content, [Txt("ثبت جلسه مطالعه", 15), note,
                             Action("ثبت ۲۵ دقیقه مطالعه", lambda *_: self.save_session(note.text))])
        total = self.db.rows("SELECT COALESCE(SUM(minutes),0) FROM sessions WHERE day=?", (today_iso(),))[0][0]
        self.panel(content, [Txt(f"زمان مطالعه ثبت‌شده امروز: {total} دقیقه", 15, GREEN)])
        return outer

    @staticmethod
    def format_time(seconds):
        return f"{seconds//60:02d}:{seconds%60:02d}"

    def toggle_focus(self, *_):
        if self.focus_running:
            if self.focus_event:
                self.focus_event.cancel()
            self.focus_running = False
        else:
            self.focus_running = True
            self.focus_event = Clock.schedule_interval(self.tick, 1)

    def tick(self, _dt):
        if self.focus_seconds > 0:
            self.focus_seconds -= 1
            if hasattr(self, "timer_label"):
                self.timer_label.text = fa(self.format_time(self.focus_seconds))
        else:
            self.focus_running = False
            if self.focus_event:
                self.focus_event.cancel()
            self.notice("زمان تمرکز تمام شد! کمی استراحت کن.")

    def reset_focus(self, *_):
        if self.focus_event:
            self.focus_event.cancel()
        self.focus_running = False
        self.focus_seconds = 25 * 60
        if hasattr(self, "timer_label"):
            self.timer_label.text = fa(self.format_time(self.focus_seconds))

    def save_session(self, note=""):
        self.db.run("INSERT INTO sessions(day,minutes,note) VALUES(?,?,?)", (today_iso(), 25, note))
        self.notice("۲۵ دقیقه مطالعه ثبت شد.")
        self.refresh_current()


if __name__ == "__main__":
    LanguagePlanner().run()
