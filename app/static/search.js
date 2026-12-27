import {bindTableSearch} from '/_starter/table-search.js';

// Keep 1.0.1 replacement order. Overlapping pairs such as ντσ use ντ first.
const replacements = Object.entries({
    αι: 'ai', ει: 'ei', οι: 'oi', ου: 'ou', ντ: 'nt', τσ: 'ts', τζ: 'tz', γκ: 'gk', γγ: 'ng', μπ: 'mp',
    α: 'a', β: 'v', γ: 'g', δ: 'd', ε: 'e', ζ: 'z', η: 'i', θ: 'th', ι: 'i', κ: 'k', λ: 'l', μ: 'm',
    ν: 'n', ξ: 'ks', ο: 'o', π: 'p', ρ: 'r', σ: 's', ς: 's', τ: 't', υ: 'y', φ: 'f', χ: 'x', ψ: 'ps', ω: 'o',
});

function normalize(value) {
    let text = value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    for (const [greek, latin] of replacements) {
        text = text.replaceAll(greek, latin);
    }
    return text;
}

bindTableSearch(
    document.getElementById('search'),
    document.getElementById('results'),
    document.getElementById('search-unavailable'),
    {normalize},
);
