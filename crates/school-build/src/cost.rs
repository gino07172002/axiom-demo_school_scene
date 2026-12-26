//! What the models take on the graphics card, counted from their files.
use crate::{compose::Built, describe::Kit};
use anyhow::{ensure, Context, Result};
use serde_json::Value;
use std::{
    collections::{BTreeMap, HashSet},
    path::Path,
};

pub struct Costs {
    /// Models, and the parts they draw if everything is drawn at once.
    pub files: usize,
    pub parts: usize,
    /// Of all models, each once.
    pub vertices: usize,
    /// Bytes of the pictures, each once however many models have it, and of the models' geometry.
    pub pictures: usize,
    pub geometry: usize,
}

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

    fn item(&self, name: &str, index: &Value) -> Result<&Value> {
        let item = index.as_u64().and_then(|i| self.list(name).get(i as usize));
        item.with_context(|| format!("an unknown one of {name}"))
    }

    fn view(&self, index: &Value) -> Result<&[u8]> {
        let view = self.item("bufferViews", index)?;
        let at = view["byteOffset"].as_u64().unwrap_or(0) as usize;
        let length = view["byteLength"].as_u64().context("a part without a length")? as usize;
        self.data.get(at..at + length).context("a part beyond the end")
    }
}

/// Bytes a picture takes on the graphics card: RGBA8, and a third more for its smaller copies.
fn decoded(picture: &[u8]) -> Result<usize> {
    ensure!(picture.starts_with(b"\x89PNG") && picture.len() > 24, "a picture that is not PNG");
    let side = |at: usize| u32::from_be_bytes([picture[at], picture[at + 1], picture[at + 2], picture[at + 3]]) as usize;
    Ok(side(16) * side(20) * 4 * 4 / 3)
}

pub fn count(kit: &Kit, built: &Built, pack: &Path) -> Result<Costs> {
    let mut placed: BTreeMap<&str, usize> = BTreeMap::new();
    for (_, mesh) in &built.placed {
        *placed.entry(mesh).or_default() += 1;
    }
    let mut costs = Costs { files: placed.len(), parts: 0, vertices: 0, pictures: 0, geometry: 0 };
    let mut seen: HashSet<Vec<u8>> = HashSet::new();
    for (name, placed) in placed {
        let path = pack.join(&kit.modules[name].path);
        costs.add(&path, placed, &mut seen).with_context(|| format!("in {}", path.display()))?;
    }
    Ok(costs)
}

impl Costs {
    fn add(&mut self, path: &Path, placed: usize, seen: &mut HashSet<Vec<u8>>) -> Result<()> {
        let glb = Glb::read(path)?;
        let mut all = 0;
        for image in glb.list("images") {
            let bytes = glb.view(&image["bufferView"])?;
            all += bytes.len();
            if !seen.contains(bytes) {
                self.pictures += decoded(bytes)?;
                seen.insert(bytes.to_vec());
            }
        }
        self.geometry += glb.data.len() - all;
        for part in glb.list("meshes").iter().filter_map(|m| m["primitives"].as_array()).flatten() {
            let corners = glb.item("accessors", &part["attributes"]["POSITION"])?["count"].as_u64();
            self.vertices += corners.context("a part without corners")? as usize;
            self.parts += placed;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_picture_costs_its_pixels_and_a_third() {
        let mut png = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR".to_vec();
        png.extend([0, 0, 1, 0, 0, 0, 0, 128, 8]);
        assert_eq!(decoded(&png).unwrap(), 256 * 128 * 4 * 4 / 3);
        assert!(decoded(b"GIF89a, and more than twenty-four bytes").is_err());
    }
}
