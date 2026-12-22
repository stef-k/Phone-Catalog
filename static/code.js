addEventListener("DOMContentLoaded", (event) => {
  // Get the search input field
  const input = document.getElementById("searchInput");

  if (input) {
    // Trigger filtering on every input change in the input field
    input.addEventListener("input", filterTable);

    // Listen globally for Escape key
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        input.value = "";      // Clear input
        filterTable();         // Reset table
        setTimeout(() => input.focus(), 0); // Ensure refocus
      }
    });
  }

});

function greekToGreeklish (text) {
  const map = {
    'αι': 'ai', 'ει': 'ei', 'οι': 'oi', 'ου': 'ou',
    'ντ': 'nt', 'τσ': 'ts', 'τζ': 'tz', 'γκ': 'gk', 'γγ': 'ng', 'μπ': 'mp',
    'Α': 'A', 'Β': 'V', 'Γ': 'G', 'Δ': 'D', 'Ε': 'E',
    'Ζ': 'Z', 'Η': 'I', 'Θ': 'TH', 'Ι': 'I', 'Κ': 'K',
    'Λ': 'L', 'Μ': 'M', 'Ν': 'N', 'Ξ': 'KS', 'Ο': 'O',
    'Π': 'P', 'Ρ': 'R', 'Σ': 'S', 'Τ': 'T', 'Υ': 'Y',
    'Φ': 'F', 'Χ': 'X', 'Ψ': 'PS', 'Ω': 'O',
    'ά': 'a', 'έ': 'e', 'ή': 'i', 'ί': 'i', 'ό': 'o',
    'ύ': 'y', 'ώ': 'o', 'ς': 's', 'ϊ': 'i', 'ΐ': 'i',
    'ϋ': 'y', 'ΰ': 'y',
    'α': 'a', 'β': 'v', 'γ': 'g', 'δ': 'd', 'ε': 'e',
    'ζ': 'z', 'η': 'i', 'θ': 'th', 'ι': 'i', 'κ': 'k',
    'λ': 'l', 'μ': 'm', 'ν': 'n', 'ξ': 'ks', 'ο': 'o',
    'π': 'p', 'ρ': 'r', 'σ': 's', 'τ': 't', 'υ': 'y',
    'φ': 'f', 'χ': 'x', 'ψ': 'ps', 'ω': 'o'
  };

  text = text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); // remove accents

  // Handle diphthongs and digraphs first
  const digraphs = ['αι', 'ει', 'οι', 'ου', 'ντ', 'τσ', 'τζ', 'γκ', 'γγ', 'μπ'];
  for (const dg of digraphs) {
    text = text.replaceAll(dg, map[dg]);
  }

  // Convert individual characters
  return text.split('').map(c => map[c] || c).join('');
}
const filterTable = () => {
  const input = document.getElementById("searchInput");
  const filter = greekToGreeklish(input.value.trim().toLowerCase());

  const table = document.getElementById("recordsTable");
  const tr = table.getElementsByTagName("tr");

  for (let i = 1; i < tr.length; i++) {
    const td = tr[i].getElementsByTagName("td");
    let rowMatch = false;

    for (let j = 0; j < td.length - 1; j++) {
      if (td[j]) {
        const txtValue = td[j].textContent || td[j].innerText;
        const normalizedText = greekToGreeklish(txtValue.toLowerCase());

        if (normalizedText.includes(filter)) {
          rowMatch = true;
        }
      }
    }

    tr[i].style.display = rowMatch ? "" : "none";
  }
};
