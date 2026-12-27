//! The HUD: the title menu, the tour's captions, the map, the prompt of what can be used, the pause menu.
use crate::{
    map::{Sheet, Target, View},
    play::{Mode, Play, Quality},
};
use axiom_core::gameplay::RuntimeCommand;
use axiom_runtime::{
    marks::Painter,
    plugin_hud::{AreaButton, AreaEvent, AreaInput, Hud, HudCommand, HudValues, HudView},
    ui::Action,
    world::RuntimeState,
};
use school_schema::Use;
use serde_json::{json, Value};
use std::borrow::Cow;

const INK: [u8; 4] = [255, 255, 255, 225];
const SHADE: [u8; 4] = [0, 0, 0, 120];

// `border` paints nothing on a Row, only `border_color` does. GAP: U-01
const DOCUMENT: &str = r##"use Studio

Window #root "" pointer_events=none:
  Stack fill:
    Stack #title fill bg=linear(0, #0a101ac8 0%, #0a101a00 58%) visible=@menu:
      Column anchor=left offset=64,-24 gap=10:
        Text @school font=40 weight=700 color=#ffffff
        Text "校園場景" font=16 color=#d9e2ea
        Box w=1 h=18
        Button #walk "自由移動" w=250 h=46 font=17 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> walk
        Button #tour "導覽模式" w=250 h=46 font=17 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> tour
        Button #open_map "校園地圖" w=250 h=46 font=17 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> map
        Button #clock @clock w=250 h=46 font=17 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> time
        Button #quality @quality w=250 h=46 font=17 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> quality
        Button #exit "離開" w=250 h=46 font=17 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> exit
      Text @place anchor=bottom-right offset=-40,-32 font=15 color=#ffffffd8
    Stack #guide fill visible=@guide:
      Column anchor=bottom-left offset=48,-44 gap=6:
        Text @place font=30 weight=700 color=#ffffff
        Text @page font=14 color=#ffffffc8
      Row anchor=bottom-right offset=-40,-40 gap=10:
        Button #back "上一處" w=96 h=36 font=14 radius=2 bg=#00000058 border=#ffffffc0 color=#ffffff pointer_events=auto -> back
        Button #next "下一處" w=96 h=36 font=14 radius=2 bg=#00000058 border=#ffffffc0 color=#ffffff pointer_events=auto -> next
        Button #guide_walk "自由移動" w=110 h=36 font=14 radius=2 bg=#00000058 border=#ffffffc0 color=#ffffff pointer_events=auto -> walk
        Button #guide_title "回到標題" w=110 h=36 font=14 radius=2 bg=#00000058 border=#ffffffc0 color=#ffffff pointer_events=auto -> title
    Stack #map fill visible=@map:
      Box #sheet fill hit pointer_events=auto
      Column anchor=top-left offset=48,24 gap=4:
        Text @sheet font=28 weight=700 color=#ffffff
        Text @sheet_hint font=13 color=#ffffffb8
      Row anchor=top-right offset=-48,32 gap=10:
        Button #campus "校園全圖" visible=@within w=124 h=36 font=14 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> campus
        Button #close_map "關閉" w=124 h=36 font=14 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> close_map
    Stack #round fill visible=@round:
      Column anchor=top-left offset=28,24 gap=2:
        Text @area font=17 weight=700 color=#ffffffe6
        Text @hour font=13 color=#ffffffb8
      Text "WASD 移動   Shift 跑步   E 使用   T 切換時段   M 地圖   Backspace 標題   Esc 暫停" anchor=bottom-left offset=28,-22 font=12 color=#ffffff90
    Stack #pause fill bg=#060a10a8 visible=@paused:
      Column anchor=center gap=12 align=center:
        Text "暫停" font=28 weight=700 color=#ffffff
        Button #resume "繼續" w=220 h=42 font=16 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> resume
        Button #pause_exit "離開" w=220 h=42 font=16 radius=2 bg=#ffffff18 border=#ffffffd0 color=#ffffff pointer_events=auto -> exit
    Row #prompt anchor=bottom-right offset=-44,-48 pad=12 gap=12 align=center radius=3 border_color=#ffffff stroke_width=1.5 visible=@prompt:
      Text "E" font=17 weight=700 color=#ffffff
      Text @verb font=17 color=#ffffff
      Text @thing font=13 color=#ffffffc8
"##;

fn call(action: &str, args: Value) -> Option<Action> {
    Some(Action::Gameplay(RuntimeCommand::Call {
        capability: school_schema::CAPABILITY.into(),
        action: action.into(),
        args,
    }))
}

impl Hud for Play {
    fn document(&self) -> Cow<'_, str> {
        Cow::Borrowed(DOCUMENT)
    }

    fn menu(&self) -> bool {
        true
    }

    fn update(&self, _state: &RuntimeState, view: &HudView, values: &mut HudValues) -> bool {
        if view.console || self.mode == Mode::Photo {
            return false;
        }
        let shown = |mode| view.playing && self.mode == mode && !self.leaving();
        values.flag("menu", shown(Mode::Title));
        values.flag("guide", shown(Mode::Tour));
        values.flag("round", shown(Mode::Walk));
        values.flag("map", shown(Mode::Map));
        if self.mode == Mode::Map {
            values.flag("within", self.view != View::Campus);
            values.text("sheet", self.sheet_name());
            let hint = if self.view == View::Campus { "點建築物看各樓層，點戶外的地方直接過去" } else { "點房間就會過去" };
            values.text("sheet_hint", hint);
        }
        values.flag("paused", !view.playing);
        values.text("school", &self.site.title);
        let hour = &self.site.times[self.time].name;
        values.text("clock", format_args!("時段：{hour}"));
        values.text("quality", if self.quality == Quality::High { "畫質：高" } else { "畫質：低" });
        values.text("hour", hour);
        values.text("place", &self.site.tour[self.shot].name);
        let (page, pages) = (self.shot + 1, self.site.tour.len());
        values.text("page", format_args!("{page} / {pages}"));
        values.text("area", self.area().map_or("校園", |a| a.name.as_str()));
        let focus = self.focus.filter(|_| shown(Mode::Walk));
        values.flag("prompt", focus.is_some());
        if let Some(index) = focus {
            let usable = &self.usables[index];
            let verb = match (&usable.what.action, self.is_on(usable)) {
                (Use::Switch { .. }, false) => "開燈",
                (Use::Switch { .. }, true) => "關燈",
                (Use::Flow { .. }, false) => "開水",
                (Use::Flow { .. }, true) => "關水",
                (_, false) => "開門",
                (_, true) => "關門",
            };
            values.text("verb", verb);
            values.text("thing", &usable.what.name);
        }
        true
    }

    fn paint(&self, _state: &RuntimeState, view: &HudView, painter: &mut Painter) {
        let [w, h] = painter.size();
        if self.mode == Mode::Map && !view.console {
            let inside = self.area().map(|a| a.id.as_str());
            Sheet::new(&self.site, self.view, [w, h]).paint(&self.site.map, self.view, self.stand(), inside, painter);
        }
        let fade = self.fade();
        if fade > 0.0 {
            painter.rect([0.0, 0.0, w, h], 0.0, [0, 0, 0, (fade * 255.0) as u8]);
        }
        if view.playing && self.mode == Mode::Walk && !self.leaving() {
            let radius = if self.focus.is_some() { 4.5 } else { 2.0 };
            painter.circle([w * 0.5, h * 0.5], radius + 1.0, SHADE);
            painter.circle([w * 0.5, h * 0.5], radius, INK);
        }
    }

    fn action(&self, _state: &RuntimeState, command: &HudCommand) -> Option<Action> {
        match command.name.as_str() {
            mode @ ("walk" | "tour" | "title") => call("mode", json!({"mode": mode, "fade": true})),
            "map" => call("mode", json!({"mode": "map"})),
            "campus" => call("map", json!({})),
            "close_map" => call("close_map", json!({})),
            "time" => call("time", json!({})),
            "quality" => {
                let level = if self.quality == Quality::High { Quality::Low } else { Quality::High };
                call("quality", json!({"level": level}))
            }
            "next" => call("tour", json!({"step": 1})),
            "back" => call("tour", json!({"step": -1})),
            "resume" => Some(Action::Resume),
            "exit" => Some(Action::Quit),
            _ => None,
        }
    }
    fn areas(&self) -> &[&str] {
        &["sheet"]
    }

    fn area(&self, _state: &RuntimeState, event: &AreaEvent) -> Option<Action> {
        if event.input != AreaInput::Click(AreaButton::Primary) || self.mode != Mode::Map {
            return None;
        }
        // The area is the window.
        let [_, _, w, h] = event.rect;
        match &Sheet::new(&self.site, self.view, [w, h]).hit(event.at)?.target {
            Target::Place(id) => call("go", json!({"id": id, "fade": true})),
            Target::Sheet(View::Campus) => call("map", json!({})),
            Target::Sheet(View::Level(building, level)) => {
                call("map", json!({"building": self.site.map.buildings[*building].name, "level": level}))
            }
        }
    }
}
