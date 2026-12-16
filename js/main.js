console.log("CyberNews JavaScript is running!");

// ===== 1. Find the elements on the page =====
const filterButtons = document.querySelectorAll("#categories button");
const cards = document.querySelectorAll(".card");
const noResults = document.querySelector("#no-results");
const searchInput = document.querySelector("#search");
const searchForm = document.querySelector('form[role="search"]');

// ===== 2. Remember the current state =====
let currentFilter = "all";
let searchTerm = "";

// ===== 3. Show or hide cards based on filter AND search =====
function updateCards() {
  let visibleCount = 0;

  cards.forEach(function (card) {
    const matchesFilter = currentFilter === "all" || card.dataset.category === currentFilter;
    const cardText = card.textContent.toLowerCase();
    const matchesSearch = cardText.includes(searchTerm);

    if (matchesFilter && matchesSearch) {
      card.hidden = false;
      visibleCount = visibleCount + 1;
    } else {
      card.hidden = true;
    }
  });

  noResults.hidden = visibleCount > 0;
  console.log("Filter:", currentFilter, "| Search:", searchTerm, "| Visible:", visibleCount);
}

// ===== 4. Category buttons =====
filterButtons.forEach(function (button) {
  button.addEventListener("click", function () {
    currentFilter = button.dataset.filter;

    filterButtons.forEach(function (btn) {
      btn.classList.remove("active");
    });
    button.classList.add("active");

    updateCards();
  });
});

// ===== 5. Live search while typing =====
searchInput.addEventListener("input", function () {
  searchTerm = searchInput.value.trim().toLowerCase();
  updateCards();
});

// ===== 6. Do not reload the page when Enter is pressed =====
searchForm.addEventListener("submit", function (event) {
  event.preventDefault();
});