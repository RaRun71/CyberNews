console.log("CyberNews JavaScript is running!");

// ===== 1. Find the elements on the page =====
const filterButtons = document.querySelectorAll("#categories button");
const grid = document.querySelector(".article-grid");
const noResults = document.querySelector("#no-results");
const searchInput = document.querySelector("#search");
const searchForm = document.querySelector('form[role="search"]');

// ===== 2. Remember the current state =====
let currentFilter = "all";
let searchTerm = "";

// ===== 3. Build one article card (safe: textContent, no innerHTML) =====
function createCard(article) {
  const card = document.createElement("article");
  card.className = "card";
  card.dataset.category = article.category;

  const badge = document.createElement("span");
  badge.className = "badge";
  badge.textContent = article.categoryLabel;

  const heading = document.createElement("h3");
  const link = document.createElement("a");
    link.href = "/article/" + article.id;
  link.textContent = article.title;
  heading.append(link);

  const summary = document.createElement("p");
  summary.textContent = article.summary;

  const time = document.createElement("time");
  time.dateTime = article.date;
  time.textContent = new Date(article.date).toLocaleDateString("en-US", {
    year: "numeric", month: "short", day: "numeric", timeZone: "UTC"
  });

  const meta = document.createElement("p");
  meta.className = "meta";
  meta.append(article.source + " · ", time);

  card.append(badge, heading, summary, meta);
  return card;
}

// ===== 4. Load the articles from the JSON file =====
async function loadArticles() {
  try {
      const response = await fetch("/api/articles");
    if (!response.ok) {
      throw new Error("HTTP status " + response.status);
    }
    const articles = await response.json();
    console.log("Articles loaded:", articles.length);

    grid.replaceChildren();
    articles.forEach(function (article) {
      grid.append(createCard(article));
    });
    updateCards();
  } catch (error) {
    grid.replaceChildren();
    console.error("Could not load articles:", error);
    noResults.textContent = "Articles could not be loaded.";
    noResults.hidden = false;
  }
}

// ===== 5. Show or hide cards based on filter AND search =====
function updateCards() {
  const cards = grid.querySelectorAll(".card");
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

// ===== 6. Category buttons =====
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

// ===== 7. Live search while typing =====
searchInput.addEventListener("input", function () {
  searchTerm = searchInput.value.trim().toLowerCase();
  updateCards();
});

// ===== 8. Do not reload the page when Enter is pressed =====
searchForm.addEventListener("submit", function (event) {
  event.preventDefault();
});

// ===== 9. Start: load the articles =====
loadArticles();