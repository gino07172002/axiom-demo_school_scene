//! The plan of the campus: where everything lies on the screen, for the eye and for the pointer.
use axiom_runtime::marks::{Painter, TextStyle};
use glam::{Vec2, Vec3};
use school_schema::{Area, Map, Site};

/// What the sheet shows.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum View {
    Campus,
    /// A building and one of its levels.
    Level(usize, usize),
}

/// What a click leads to.
#[derive(Clone, Debug, PartialEq)]
pub enum Target {
    /// Another sheet.
    Sheet(View),
    /// The area with this ID.
    Place(String),
}

pub struct Cell {
    /// Each `[x, y, w, h]` in the window.
    pub rects: Vec<[f32; 4]>,
    /// Where the name is.
    middle: [f32; 4],
    pub name: String,
    pub target: Target,
    look: Look,
}

#[derive(Clone, Copy, PartialEq)]
enum Look {
    Room,
    /// Outdoors, or a way to somewhere: weaker.
    Open,
    /// A building: one shape of all its rooms.
    House,
    /// A storey to choose on the right, and the one that is shown.
    Button { chosen: bool },
}

/// Room for the heading, the storeys on the right and the hints below, in logical pixels.
const LEFT: f32 = 48.0;
const TOP: f32 = 104.0;
const RIGHT: f32 = 196.0;
const BOTTOM: f32 = 72.0;
/// Metres left free around a building.
const EDGE: f32 = 1.5;

// Mixed in linear light: what looks black lets much of a bright picture through.
const DARK: [u8; 4] = [8, 12, 18, 252];
const PAPER: [u8; 4] = [30, 36, 44, 255];
/// A house on the plan of the campus, and one that is pointed at.
const HOUSE: [u8; 4] = [78, 86, 97, 255];
const HOUSE_LIT: [u8; 4] = [138, 148, 160, 255];
const LINE: [u8; 4] = [255, 255, 255, 208];
const FAINT: [u8; 4] = [255, 255, 255, 84];
const HERE: [u8; 4] = [255, 214, 110, 255];
const LEAVES: [u8; 4] = [150, 190, 150, 70];

/// A button for a storey, and the gap between two.
const BUTTON: [f32; 2] = [124.0, 40.0];
const GAP: f32 = 10.0;

type Flat = (Vec2, Vec2);

fn flat(a: &Area) -> Flat {
    (Vec2::new(a.min[0], a.min[2]), Vec2::new(a.max[0], a.max[2]))
}

fn around(all: impl Iterator<Item = Flat>) -> Flat {
    all.reduce(|a, b| (a.0.min(b.0), a.1.max(b.1))).unwrap_or((Vec2::ZERO, Vec2::ONE))
}

fn size_of([_, _, w, h]: &[f32; 4]) -> f32 {
    w * h
}

fn holds([x, y, w, h]: &[f32; 4], p: [f32; 2]) -> bool {
    (*x..=x + w).contains(&p[0]) && (*y..=y + h).contains(&p[1])
}

pub struct Sheet {
    /// Later ones lie on earlier ones.
    pub cells: Vec<Cell>,
    /// Metres to pixels.
    from: Vec2,
    to: Vec2,
    scale: f32,
}

impl Sheet {
    /// `size`: of the window.
    pub fn new(site: &Site, view: View, size: [f32; 2]) -> Self {
        let find = |id: &String| site.areas.iter().find(|a| a.id == *id);
        let (lo, hi) = match view {
            View::Campus => (site.map.plot[0].into(), site.map.plot[1].into()),
            View::Level(building, _) => {
                // All storeys, so that one lies where the other did.
                let ids = site.map.buildings[building].levels.iter().flat_map(|l| &l.areas);
                let (lo, hi) = around(ids.filter_map(find).map(flat));
                (lo - EDGE, hi + EDGE)
            }
        };
        let room = Vec2::new(size[0] - LEFT - RIGHT, size[1] - TOP - BOTTOM).max(Vec2::ONE);
        let scale = (room / (hi - lo).max(Vec2::ONE)).min_element();
        let to = Vec2::new(LEFT, TOP) + (room - (hi - lo) * scale) / 2.0;
        let mut sheet = Self { cells: vec![], from: lo, to, scale };
        let area = |a: &Area| {
            let open = matches!(a.kind.as_str(), "corridor" | "roof") || site.map.outdoors.contains(&a.id);
            let look = if open { Look::Open } else { Look::Room };
            let rect = sheet.rect(flat(a));
            Cell { rects: vec![rect], middle: rect, name: a.name.clone(), target: Target::Place(a.id.clone()), look }
        };
        let mut cells = vec![];
        match view {
            View::Campus => {
                let of_a_building = |id: &&String| view_of(&site.map, Some(id)) != View::Campus;
                cells.extend(site.map.outdoors.iter().filter(|id| !of_a_building(id)).filter_map(find).map(area));
                cells.sort_by(|a, b| size_of(&b.middle).total_cmp(&size_of(&a.middle)));
                for (i, b) in site.map.buildings.iter().enumerate() {
                    let ground = b.levels.iter().take(1).flat_map(|l| &l.areas).filter_map(find);
                    let rects: Vec<_> = ground.clone().map(|a| sheet.rect(flat(a))).collect();
                    let all = sheet.rect(around(ground.map(flat)));
                    // In the middle of the whole, unless that is no block: then in its largest room.
                    let block = rects.iter().map(size_of).sum::<f32>() > 0.75 * size_of(&all);
                    let largest = rects.iter().copied().max_by(|a, b| size_of(a).total_cmp(&size_of(b)));
                    let middle = largest.filter(|_| !block).unwrap_or(all);
                    let target = Target::Sheet(View::Level(i, 0));
                    cells.push(Cell { rects, middle, name: b.name.clone(), target, look: Look::House });
                }
            }
            View::Level(building, level) => {
                let levels = &site.map.buildings[building].levels;
                cells.extend(levels[level].areas.iter().filter_map(find).map(area));
                cells.sort_by(|a, b| size_of(&b.middle).total_cmp(&size_of(&a.middle)));
                // The highest one on top; none to choose where there is only one.
                for (i, l) in levels.iter().enumerate().filter(|_| levels.len() > 1) {
                    let above = (levels.len() - 1 - i) as f32;
                    let rect = [size[0] - 48.0 - BUTTON[0], TOP + above * (BUTTON[1] + GAP), BUTTON[0], BUTTON[1]];
                    let look = Look::Button { chosen: i == level };
                    let target = Target::Sheet(View::Level(building, i));
                    cells.push(Cell { rects: vec![rect], middle: rect, name: l.name.clone(), target, look });
                }
            }
        }
        sheet.cells = cells;
        sheet
    }

    fn at(&self, p: Vec2) -> Vec2 {
        self.to + (p - self.from) * self.scale
    }

    fn rect(&self, (lo, hi): Flat) -> [f32; 4] {
        let (a, size) = (self.at(lo), (hi - lo) * self.scale);
        [a.x, a.y, size.x, size.y]
    }

    pub fn hit(&self, p: [f32; 2]) -> Option<&Cell> {
        self.cells.iter().rev().find(|c| c.rects.iter().any(|r| holds(r, p)))
    }

    /// `stand`: where the person is and looks; `inside`: the area they are in.
    pub fn paint(&self, map: &Map, view: View, stand: (Vec3, f32), inside: Option<&str>, painter: &mut Painter) {
        let [w, h] = painter.size();
        painter.rect([0.0, 0.0, w, h], 0.0, DARK);
        if view == View::Campus {
            let plot = self.rect((map.plot[0].into(), map.plot[1].into()));
            painter.rect(plot, 0.0, PAPER);
            painter.outline(plot, 1.0, FAINT);
            for tree in &map.trees {
                painter.circle(self.at((*tree).into()).to_array(), (1.9 * self.scale).max(2.0), LEAVES);
            }
        }
        let over = painter.pointer().and_then(|p| self.hit(p));
        let mut here = view == View::Campus;
        for cell in &self.cells {
            // A line around all rooms, and none between them.
            if cell.look == Look::House {
                let lit = over.is_some_and(|o| o.target == cell.target);
                for [x, y, w, h] in &cell.rects {
                    painter.rect([x - 1.0, y - 1.0, w + 2.0, h + 2.0], 0.0, LINE);
                }
                for [x, y, w, h] in &cell.rects {
                    painter.rect([x - 0.2, y - 0.2, w + 0.4, h + 0.4], 0.0, if lit { HOUSE_LIT } else { HOUSE });
                }
                continue;
            }
            let pointed = over.is_some_and(|o| o.target == cell.target);
            let within = matches!(&cell.target, Target::Place(id) if inside == Some(id));
            here |= within;
            let marked = within || cell.look == Look::Button { chosen: true };
            let strength = if pointed { 90 } else if cell.look == Look::Open { 14 } else { 34 };
            let line = if marked { HERE } else if cell.look == Look::Open && !pointed { FAINT } else { LINE };
            for rect in &cell.rects {
                painter.rect(*rect, 0.0, [255, 255, 255, strength]);
                painter.outline(*rect, if marked || pointed { 2.0 } else { 1.0 }, line);
            }
        }
        // Names lie on all lines.
        for cell in &self.cells {
            label(cell, painter);
        }
        if here {
            self.arrow(stand, painter);
        }
        if let Some(cell) = over {
            let style = TextStyle { size: 18.0, weight: 700, ..Default::default() };
            painter.text([w / 2.0, h - BOTTOM / 2.0], [0.5, 0.5], &one_line(&cell.name), &style);
        }
        let north = TextStyle { size: 13.0, color: LINE, ..Default::default() };
        let [x, y] = [w - 48.0 - BUTTON[0] / 2.0, h - BOTTOM - 24.0];
        painter.line([x, y], [x, y - 34.0], 1.5, LINE);
        painter.line([x, y - 34.0], [x - 5.0, y - 25.0], 1.5, LINE);
        painter.line([x, y - 34.0], [x + 5.0, y - 25.0], 1.5, LINE);
        painter.text([x, y + 4.0], [0.5, 0.0], "北", &north);
    }

    fn arrow(&self, (feet, yaw): (Vec3, f32), painter: &mut Painter) {
        let p = self.at(Vec2::new(feet.x, feet.z));
        let way = Vec2::new(yaw.sin(), -yaw.cos());
        painter.circle(p.to_array(), 15.0, [HERE[0], HERE[1], HERE[2], 60]);
        let corners = [(12.0, 0.0), (-6.0, 7.0), (-2.5, 0.0), (-6.0, -7.0)].map(|(along, aside)| (p + way * along + way.perp() * aside).to_array());
        for (width, color) in [(6.0, [0, 0, 0, 220]), (3.0, HERE)] {
            for i in 0..4 {
                painter.line(corners[i], corners[(i + 1) % 4], width, color);
            }
            painter.line(corners[0], corners[2], width, color);
        }
    }
}

fn one_line(name: &str) -> String {
    name.split_whitespace().collect::<Vec<_>>().join(" ")
}

/// The name in the middle of its cell, on several lines where it must be; none where it has no room.
fn label(cell: &Cell, painter: &mut Painter) {
    let [x, y, w, h] = cell.middle;
    let color = if cell.look == Look::Open { [255, 255, 255, 190] } else { [255; 4] };
    // Rather smaller letters than a broken word.
    for (whole, size) in [(true, 15.0), (true, 13.0), (true, 11.0), (false, 15.0), (false, 13.0), (false, 11.0)] {
        let style = TextStyle { size, color, ..Default::default() };
        let Some(lines) = wrap(&cell.name, w - 6.0, whole, |s| painter.text_size(s, &style)[0]) else { continue };
        let high = size * 1.3;
        if lines.len() as f32 * high > h - 2.0 {
            continue;
        }
        let first = y + h / 2.0 - (lines.len() - 1) as f32 * high / 2.0;
        for (i, line) in lines.iter().enumerate() {
            painter.text([x + w / 2.0, first + i as f32 * high], [0.5, 0.5], line, &style);
        }
        return;
    }
}

/// The words of a Japanese name: a new one begins after a space, where katakana begin or end, and
/// before a dot.
fn words(name: &str) -> Vec<String> {
    let katakana = |c: char| ('ァ'..='ヺ').contains(&c) || c == 'ー';
    let mut words: Vec<String> = vec![];
    for part in name.split_whitespace() {
        let mut before = None;
        for c in part.chars() {
            match (before, words.last_mut()) {
                (Some(b), Some(word)) if c != '・' && (b == '・' || katakana(b) == katakana(c)) => word.push(c),
                _ => words.push(c.into()),
            }
            before = Some(c);
        }
    }
    words
}

/// The lines of a name, each no wider than `width`; none if that cannot be. `whole`: words are not
/// broken.
fn wrap(name: &str, width: f32, whole: bool, measure: impl Fn(&str) -> f32) -> Option<Vec<String>> {
    let all = one_line(name);
    if measure(&all) <= width {
        return Some(vec![all]);
    }
    let words = words(name);
    if words.iter().all(|w| measure(w) <= width) {
        return Some(words);
    }
    if whole {
        return None;
    }
    words.iter().map(|w| broken(w, width, &measure)).collect::<Option<Vec<_>>>().map(|lines| lines.concat())
}

/// A word on as few lines as can be, all of them about as long; none with a single letter to a line.
fn broken(word: &str, width: f32, measure: impl Fn(&str) -> f32) -> Option<Vec<String>> {
    let letters: Vec<char> = word.chars().collect();
    let at_most = |n: usize| {
        let (mut lines, mut from) = (vec![], 0);
        while from < letters.len() {
            let mut to = (from + n).min(letters.len());
            // These do not begin a line.
            while to < letters.len() && to > from + 1 && "ーッャュョァィゥェォ・".contains(letters[to]) {
                to -= 1;
            }
            lines.push(letters[from..to].iter().collect::<String>());
            from = to;
        }
        lines
    };
    let fits = |lines: &Vec<String>| lines.iter().all(|l| measure(l) <= width);
    let ways = (2..=letters.len().max(2)).map(at_most).filter(fits);
    ways.min_by_key(Vec::len)
}

/// The sheet on which an area is.
pub fn view_of(map: &Map, area: Option<&str>) -> View {
    let Some(area) = area else { return View::Campus };
    let on = |l: &school_schema::Level| l.areas.iter().any(|a| a == area);
    let found = map.buildings.iter().enumerate().find_map(|(i, b)| Some(View::Level(i, b.levels.iter().position(on)?)));
    found.unwrap_or(View::Campus)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_name_is_broken_between_words_or_evenly_or_left_out() {
        let wide = |s: &str| s.chars().count() as f32 * 10.0;
        let wrap = |name, width, whole| wrap(name, width, whole, wide).map(|l| l.join("/"));
        assert_eq!(wrap("教室  1-1", 100.0, true).unwrap(), "教室 1-1");
        assert_eq!(wrap("教室  1-1", 30.0, true).unwrap(), "教室/1-1");
        assert_eq!(wrap("女子トイレ", 40.0, true).unwrap(), "女子/トイレ");
        assert_eq!(wrap("多目的トイレ・給湯室", 40.0, true).unwrap(), "多目的/トイレ/・給湯室");
        assert_eq!(wrap("体育館階段", 40.0, true), None);
        assert_eq!(wrap("体育館階段", 40.0, false).unwrap(), "体育館/階段");
        assert_eq!(wrap("バスケットコート", 30.0, false).unwrap(), "バス/ケット/コート");
        assert_eq!(wrap("女子トイレ", 5.0, false), None);
    }
}
