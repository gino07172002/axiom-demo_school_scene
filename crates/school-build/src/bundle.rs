//! Puts modules that use the same pictures into one file. The engine shares pictures only within a
//! file (GAP: E-07) and takes 128 files (GAP: E-27), so every module on its own would cost the
//! graphics card several copies of the same plaster. An entity then draws its part of the file and
//! hides the others.
//!
//! That is not free: the engine writes the parameters of hidden parts too, and takes 8192 of them
//! in a picture (GAP: E-28). So two files become one only where that saves most for its cost.
use crate::{compose::Built, describe::Kit};
use anyhow::{ensure, Context, Result};
use serde_json::{json, Map, Value};
use std::{
    collections::{BTreeMap, BTreeSet, HashMap},
    path::Path,
};

/// Parts, hidden ones included, if everything there is were drawn at once.
pub const PARTS: usize = 7_000;
/// What the engine takes in one file, and names in `hidden`.
const PICTURES: usize = 128;
const FILE_PARTS: usize = 256;
const HIDDEN: usize = 64;
const DECODED: usize = 268_435_456;

const FOLDER: &str = "bundle";

struct Glb {
    json: Value,
    data: Vec<u8>,
}

impl Glb {
    fn read(path: &Path) -> Result<Self> {
        let bytes = std::fs::read(path)?;
        let word = |at: usize| -> Result<usize> {
            let word = bytes.get(at..at + 4).context("the file ends early")?;
            Ok(u32::from_le_bytes(word.try_into()?) as usize)
        };
        ensure!(bytes.starts_with(b"glTF"), "not a GLB");
        let end = 20 + word(12)?;
        let json = serde_json::from_slice(bytes.get(20..end).context("the file ends early")?)?;
        let data = bytes.get(end + 8..).context("no binary part")?.to_vec();
        Ok(Self { json, data })
    }

    fn list(&self, name: &str) -> &[Value] {
        self.json[name].as_array().map_or(&[], Vec::as_slice)
    }

    fn view(&self, index: &Value) -> Result<&[u8]> {
        let view = index.as_u64().and_then(|i| self.list("bufferViews").get(i as usize));
        let view = view.context("an unknown part of the file")?;
        let at = view["byteOffset"].as_u64().unwrap_or(0) as usize;
        let length = view["byteLength"].as_u64().context("a part without a length")? as usize;
        self.data.get(at..at + length).context("a part beyond the end")
    }

    fn write(&self, path: &Path) -> Result<()> {
        let mut json = serde_json::to_vec(&self.json)?;
        json.resize(json.len().next_multiple_of(4), b' ');
        let mut out = Vec::with_capacity(28 + json.len() + self.data.len());
        out.extend(b"glTF");
        for n in [2, 28 + json.len() + self.data.len(), json.len()] {
            out.extend(u32::try_from(n)?.to_le_bytes());
        }
        out.extend(b"JSON");
        out.extend(json);
        out.extend(u32::try_from(self.data.len())?.to_le_bytes());
        out.extend(b"BIN\0");
        out.extend(&self.data);
        std::fs::write(path, out).with_context(|| format!("write {}", path.display()))
    }
}

/// Bytes a picture takes on the graphics card: RGBA8 without mip levels (GAP: E-01, E-08).
fn decoded(picture: &[u8]) -> Result<usize> {
    ensure!(picture.starts_with(b"\x89PNG") && picture.len() > 24, "a picture that is not PNG");
    let side = |at: usize| u32::from_be_bytes([picture[at], picture[at + 1], picture[at + 2], picture[at + 3]]) as usize;
    Ok(side(16) * side(20) * 4)
}

/// One file of the library.
#[derive(Clone)]
struct Bundle {
    modules: Vec<String>,
    /// Numbers of its pictures.
    pictures: BTreeSet<usize>,
    parts: usize,
    placed: usize,
    geometry: usize,
}

pub struct Bundles {
    list: Vec<(String, Bundle)>,
    /// Bytes of every picture.
    sizes: Vec<usize>,
}

impl Bundles {
    pub fn files(&self) -> usize {
        self.list.len()
    }
    pub fn parts(&self) -> usize {
        self.list.iter().map(|(_, b)| b.parts * b.placed).sum()
    }
    /// Pictures and geometry on the graphics card.
    pub fn bytes(&self) -> usize {
        self.list.iter().map(|(_, b)| b.geometry + self.pictures(&b.pictures)).sum()
    }
    fn pictures(&self, of: &BTreeSet<usize>) -> usize {
        of.iter().map(|i| self.sizes[*i]).sum()
    }
    /// For the report: name, modules, megabytes.
    pub fn describe(&self) -> Value {
        let mb = |b: &Bundle| ((b.geometry + self.pictures(&b.pictures)) as f64 / 1e4).round() / 100.0;
        self.list.iter().map(|(id, b)| (id.clone(), json!({"modules": b.modules, "video_mb": mb(b)}))).collect::<Map<_, _>>().into()
    }
}

/// What a file of both would be; None if the engine did not take it.
fn joined(a: &Bundle, b: &Bundle, sizes: &[usize]) -> Option<Bundle> {
    let pictures: BTreeSet<usize> = a.pictures.union(&b.pictures).copied().collect();
    let both = Bundle {
        modules: a.modules.iter().chain(&b.modules).cloned().collect(),
        parts: a.parts + b.parts,
        placed: a.placed + b.placed,
        geometry: a.geometry + b.geometry,
        pictures,
    };
    let fits = both.pictures.len() <= PICTURES
        && both.parts <= FILE_PARTS
        && both.modules.len() <= HIDDEN + 1
        && both.pictures.iter().map(|i| sizes[*i]).sum::<usize>() <= DECODED;
    fits.then_some(both)
}

/// Decides which modules share a file.
fn group(mut list: Vec<Bundle>, sizes: &[usize], most: usize) -> Vec<Bundle> {
    let mut total: usize = list.iter().map(|b| b.parts * b.placed).sum();
    loop {
        let mut best: Option<(f64, usize, usize, usize, Bundle)> = None;
        for i in 0..list.len() {
            for j in i + 1..list.len() {
                let (a, b) = (&list[i], &list[j]);
                let saved: usize = a.pictures.intersection(&b.pictures).map(|p| sizes[*p]).sum();
                let cost = a.parts * b.placed + b.parts * a.placed;
                let gain = saved as f64 / cost as f64;
                if saved == 0 || total + cost > most || best.as_ref().is_some_and(|(g, ..)| gain <= *g) {
                    continue;
                }
                if let Some(both) = joined(a, b, sizes) {
                    best = Some((gain, i, j, cost, both));
                }
            }
        }
        let Some((_, i, j, cost, both)) = best else { return list };
        total += cost;
        list.remove(j);
        list[i] = both;
    }
}

/// The name by which an entity hides a module: unlike that of any material.
fn part(module: &str) -> String {
    format!("module:{module}")
}

/// Adds things of a file to those of another, equal ones once. Returns where each went.
fn once(all: &mut Vec<Value>, seen: &mut HashMap<String, usize>, more: impl Iterator<Item = Value>) -> Vec<usize> {
    more.map(|v| {
        *seen.entry(v.to_string()).or_insert_with(|| {
            all.push(v);
            all.len() - 1
        })
    })
    .collect()
}

/// Every `index` below `value` that names a texture.
fn textures(value: &mut Value, to: &[usize]) {
    match value {
        Value::Object(map) => {
            for (key, v) in map.iter_mut() {
                match v.get("index").and_then(Value::as_u64) {
                    Some(i) if key.ends_with("Texture") => v["index"] = to[i as usize].into(),
                    _ => textures(v, to),
                }
            }
        }
        Value::Array(items) => items.iter_mut().for_each(|v| textures(v, to)),
        _ => {}
    }
}

fn moved(value: &mut Value, by: usize) {
    if let Some(i) = value.as_u64() {
        *value = (i as usize + by).into();
    }
}

/// One file of several modules.
fn join(modules: &[(&str, &Glb)]) -> Result<Glb> {
    let mut data: Vec<u8> = vec![];
    let mut lists: BTreeMap<&str, Vec<Value>> = BTreeMap::new();
    let mut seen: BTreeMap<&str, HashMap<String, usize>> = BTreeMap::new();
    let mut pictures: HashMap<&[u8], usize> = HashMap::new();
    let (mut roots, mut extensions) = (vec![], BTreeSet::new());
    for (name, glb) in modules {
        extensions.extend(glb.list("extensionsUsed").iter().filter_map(Value::as_str));
        ensure!(glb.list("skins").is_empty() && glb.list("animations").is_empty(), "{name} is not a still model");
        let mut add = |bytes: &[u8], mut view: Value, views: &mut Vec<Value>| {
            data.resize(data.len().next_multiple_of(4), 0);
            view["byteOffset"] = data.len().into();
            data.extend(bytes);
            views.push(view);
            views.len() - 1
        };
        let mut to_image = vec![];
        for image in glb.list("images") {
            let bytes = glb.view(&image["bufferView"])?;
            let next = lists.entry("images").or_default().len();
            let at = *pictures.entry(bytes).or_insert(next);
            if at == next {
                let view = add(bytes, json!({"buffer": 0, "byteLength": bytes.len()}), lists.entry("bufferViews").or_default());
                let mut image = image.clone();
                image["bufferView"] = view.into();
                lists.entry("images").or_default().push(image);
            }
            to_image.push(at);
        }
        let mut unique = |kind: &'static str, more: Vec<Value>| once(lists.entry(kind).or_default(), seen.entry(kind).or_default(), more.into_iter());
        let to_sampler = unique("samplers", glb.list("samplers").to_vec());
        let mut more = glb.list("textures").to_vec();
        for t in &mut more {
            let source = t["source"].as_u64().context("a texture without a picture")? as usize;
            t["source"] = to_image[source].into();
            if let Some(s) = t.get("sampler").and_then(Value::as_u64) {
                t["sampler"] = to_sampler[s as usize].into();
            }
        }
        let to_texture = unique("textures", more);
        let mut more = glb.list("materials").to_vec();
        more.iter_mut().for_each(|m| textures(m, &to_texture));
        let to_material = unique("materials", more);
        let mut to_accessor = vec![];
        for accessor in glb.list("accessors") {
            ensure!(accessor.get("sparse").is_none(), "{name} has sparse numbers");
            let of = accessor["bufferView"].as_u64().context("numbers from nowhere")? as usize;
            let bytes = glb.view(&accessor["bufferView"])?;
            let view = add(bytes, glb.list("bufferViews")[of].clone(), lists.entry("bufferViews").or_default());
            let mut accessor = accessor.clone();
            accessor["bufferView"] = view.into();
            let all = lists.entry("accessors").or_default();
            all.push(accessor);
            to_accessor.push(all.len() - 1);
        }
        let first = lists.entry("meshes").or_default().len();
        for mesh in glb.list("meshes") {
            let mut mesh = mesh.clone();
            for p in mesh["primitives"].as_array_mut().context("a mesh without parts")? {
                let numbers = |v: &mut Value| {
                    if let Some(i) = v.as_u64() {
                        *v = to_accessor[i as usize].into();
                    }
                };
                p["attributes"].as_object_mut().context("a part without corners")?.values_mut().for_each(numbers);
                if let Some(v) = p.get_mut("indices") {
                    numbers(v);
                }
                if let Some(m) = p.get("material").and_then(Value::as_u64) {
                    p["material"] = to_material[m as usize].into();
                }
            }
            lists.entry("meshes").or_default().push(mesh);
        }
        let nodes = lists.entry("nodes").or_default();
        let base = nodes.len();
        for node in glb.list("nodes") {
            let mut node = node.clone();
            node["name"] = part(name).into();
            if let Some(m) = node.get_mut("mesh") {
                moved(m, first);
            }
            if let Some(children) = node.get_mut("children").and_then(Value::as_array_mut) {
                children.iter_mut().for_each(|c| moved(c, base));
            }
            nodes.push(node);
        }
        let scene = &glb.list("scenes").first().context("no scene")?["nodes"];
        for root in scene.as_array().context("an empty scene")? {
            let mut root = root.clone();
            moved(&mut root, base);
            roots.push(root);
        }
    }
    data.resize(data.len().next_multiple_of(4), 0);
    let mut json = json!({
        "asset": {"version": "2.0", "generator": "school-build"},
        "scene": 0,
        "scenes": [{"nodes": roots}],
        "buffers": [{"byteLength": data.len()}],
    });
    if !extensions.is_empty() {
        json["extensionsUsed"] = json!(extensions);
    }
    for (kind, list) in lists {
        if !list.is_empty() {
            json[kind] = list.into();
        }
    }
    Ok(Glb { json, data })
}

/// Reads the modules that are placed and decides which of them share a file.
pub fn plan(kit: &Kit, built: &Built, pack: &Path) -> Result<Bundles> {
    let mut placed: BTreeMap<&str, usize> = BTreeMap::new();
    for (_, mesh) in &built.placed {
        *placed.entry(mesh).or_default() += 1;
    }
    let (mut numbers, mut sizes) = (HashMap::<Vec<u8>, usize>::new(), vec![]);
    let mut list = vec![];
    for (name, placed) in placed {
        let path = pack.join(&kit.modules[name].path);
        let file = || format!("in {}", path.display());
        let glb = Glb::read(&path).with_context(file)?;
        let (mut pictures, mut all) = (BTreeSet::new(), 0);
        for image in glb.list("images") {
            let bytes = glb.view(&image["bufferView"]).with_context(file)?;
            all += bytes.len();
            let n = match numbers.get(bytes) {
                Some(n) => *n,
                None => {
                    sizes.push(decoded(bytes).with_context(file)?);
                    numbers.insert(bytes.to_vec(), sizes.len() - 1);
                    sizes.len() - 1
                }
            };
            pictures.insert(n);
        }
        let parts = glb.list("meshes").iter().map(|m| m["primitives"].as_array().map_or(0, Vec::len)).sum();
        list.push(Bundle { modules: vec![name.to_owned()], pictures, parts, placed, geometry: glb.data.len() - all });
    }
    let list = group(list, &sizes, PARTS);
    let mut count = 0;
    let mut name = |b: &Bundle| {
        if let [one] = b.modules.as_slice() {
            return one.clone();
        }
        count += 1;
        format!("bundle.{count}")
    };
    Ok(Bundles { list: list.into_iter().map(|b| (name(&b), b)).collect(), sizes })
}

/// Writes the files and makes the world use them.
pub fn write(bundles: &Bundles, kit: &Kit, world: &mut Value, pack: &Path) -> Result<()> {
    let folder = pack.join(FOLDER);
    // Its files are all made here.
    if folder.exists() {
        std::fs::remove_dir_all(&folder)?;
    }
    std::fs::create_dir_all(&folder)?;
    let mut library = Map::new();
    let mut of: BTreeMap<&str, (&str, Vec<String>)> = BTreeMap::new();
    for (id, bundle) in &bundles.list {
        if let [one] = bundle.modules.as_slice() {
            library.insert(id.clone(), json!({"path": kit.modules[one].path}));
            continue;
        }
        let files = bundle.modules.iter().map(|m| {
            let path = pack.join(&kit.modules[m].path);
            Glb::read(&path).with_context(|| format!("in {}", path.display()))
        });
        let files = files.collect::<Result<Vec<_>>>()?;
        let modules: Vec<(&str, &Glb)> = bundle.modules.iter().map(String::as_str).zip(&files).collect();
        let path = format!("{FOLDER}/{id}.glb");
        join(&modules).with_context(|| format!("in {id}"))?.write(&pack.join(&path))?;
        library.insert(id.clone(), json!({"path": path}));
        for m in &bundle.modules {
            let others = bundle.modules.iter().filter(|o| *o != m).map(|o| part(o)).collect();
            of.insert(m, (id, others));
        }
    }
    world["resources"]["render.mesh_library"]["meshes"] = library.into();
    for entity in world["entities"].as_array_mut().context("no entities")? {
        let Some(visual) = entity["components"].get_mut("render.static_mesh") else { continue };
        if let Some((id, others)) = visual["mesh"].as_str().and_then(|m| of.get(m)) {
            visual["hidden"] = json!(others);
            visual["mesh"] = json!(id);
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn bundle(name: &str, pictures: &[usize], parts: usize, placed: usize) -> Bundle {
        Bundle { modules: vec![name.into()], pictures: pictures.iter().copied().collect(), parts, placed, geometry: 1 }
    }

    fn names(list: &[Bundle]) -> Vec<String> {
        list.iter().map(|b| b.modules.join("+")).collect()
    }

    #[test]
    fn what_shares_most_for_its_cost_goes_together_first() {
        let sizes = [1000, 1000, 10];
        let list = || vec![bundle("room", &[0, 1], 10, 1), bundle("door", &[0, 2], 2, 60), bundle("hall", &[0, 1], 10, 1), bundle("sign", &[2], 1, 1)];
        // 10·1 + 10·1 more parts for two pictures; the door would cost 10·60 for one.
        assert_eq!(names(&group(list(), &sizes, 10 + 120 + 10 + 1 + 20)), ["room+hall", "door", "sign"]);
        assert_eq!(names(&group(list(), &sizes, 141)), ["room", "door", "hall", "sign"], "no parts to spare");
        assert_eq!(names(&group(list(), &sizes, 100_000)).len(), 1);
    }

    #[test]
    fn a_file_stays_within_what_the_engine_takes() {
        let sizes = vec![4; 200];
        let many: Vec<usize> = (0..100).collect();
        let other: Vec<usize> = (99..199).collect();
        assert!(joined(&bundle("a", &many, 1, 1), &bundle("b", &other, 1, 1), &sizes).is_none(), "199 pictures");
        assert!(joined(&bundle("a", &many, 200, 1), &bundle("b", &many, 57, 1), &sizes).is_none(), "257 parts");
        assert!(joined(&bundle("a", &many, 200, 1), &bundle("b", &many, 56, 1), &sizes).is_some());
    }

    /// A model of one triangle with one picture.
    fn model(corner: f32, picture: &[u8], colour: f32) -> Glb {
        let mut data: Vec<u8> = [corner, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0].iter().flat_map(|v| v.to_le_bytes()).collect();
        data.extend(picture);
        let json = json!({
            "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": "x"}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "material": 0}]}],
            "materials": [{"name": "m", "pbrMetallicRoughness": {"roughnessFactor": colour, "baseColorTexture": {"index": 0}}}],
            "textures": [{"source": 0}], "images": [{"bufferView": 1, "mimeType": "image/png"}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
            "bufferViews": [{"buffer": 0, "byteLength": 36}, {"buffer": 0, "byteOffset": 36, "byteLength": picture.len()}],
        });
        Glb { json, data }
    }

    #[test]
    fn equal_pictures_and_materials_are_kept_once_and_every_part_keeps_its_own() {
        let files = [model(5.0, b"one", 0.5), model(6.0, b"one", 0.5), model(7.0, b"other", 0.5), model(8.0, b"one", 0.9)];
        let modules: Vec<(&str, &Glb)> = ["a", "b", "c", "d"].into_iter().zip(&files).collect();
        let all = join(&modules).unwrap();
        assert_eq!((all.list("images").len(), all.list("materials").len(), all.list("nodes").len()), (2, 3, 4));
        for (i, (name, picture, corner, rough)) in [("a", &b"one"[..], 5.0, 0.5), ("b", &b"one"[..], 6.0, 0.5), ("c", &b"other"[..], 7.0, 0.5), ("d", &b"one"[..], 8.0, 0.9)].into_iter().enumerate() {
            let node = &all.list("nodes")[i];
            assert_eq!(node["name"], json!(part(name)));
            let p = &all.list("meshes")[node["mesh"].as_u64().unwrap() as usize]["primitives"][0];
            let numbers = &all.list("accessors")[p["attributes"]["POSITION"].as_u64().unwrap() as usize];
            assert_eq!(all.view(&numbers["bufferView"]).unwrap()[..4], f32::to_le_bytes(corner));
            let m = &all.list("materials")[p["material"].as_u64().unwrap() as usize]["pbrMetallicRoughness"];
            assert_eq!(m["roughnessFactor"], json!(rough as f32));
            let t = &all.list("textures")[m["baseColorTexture"]["index"].as_u64().unwrap() as usize];
            let image = &all.list("images")[t["source"].as_u64().unwrap() as usize];
            assert_eq!(all.view(&image["bufferView"]).unwrap(), picture);
        }
    }
}
