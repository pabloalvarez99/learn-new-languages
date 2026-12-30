// ============================================
// INTEGRACION - COLECCIONES
// ============================================
use std::collections::{BTreeMap, HashMap, HashSet};

fn word_count(text: &str) -> HashMap<String, usize> {
    // TODO: cuenta palabras
    HashMap::new()
}

fn unique(nums: &[i32]) -> Vec<i32> {
    // TODO: elimina duplicados preservando orden
    Vec::new()
}

fn main() {
    // BTreeMap ordena las claves: un HashMap las imprime en otro orden cada vez.
    let count: BTreeMap<_, _> = word_count("hola hola mundo").into_iter().collect();
    println!("count: {:?}", count);
    println!("unique: {:?}", unique(&[1, 2, 2, 3]));
}

