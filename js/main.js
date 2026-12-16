console.log("CyberNews JavaScript is running!");

// ===== Category filter =====

// 1. Find buttons, cards and the "no results" message
const filterButtons = document.querySelectorAll("#categories button");
const cards = document.querySelectorAll(".card");
const noResults = document.querySelector("#no-results");

// 2. Give every button a "click" listener
filterButtons.forEach(function (button) {
  button.addEventListener("click", function () {
    const selected = button.dataset.filter;
    console.log("Filter selected:", selected);

    // 3. Mark only the clicked button as active
    filterButtons.forEach(function (btn) {
      btn.classList.remove("active");
    });
    button.classList.add("active");

    // 4. Show matching cards, hide the others – and count the visible ones
    let visibleCount = 0;
    cards.forEach(function (card) {
      if (selected === "all" || card.dataset.category === selected) {
        card.hidden = false;
        visibleCount = visibleCount + 1;
      } else {
        card.hidden = true;
      }
    });

    // 5. Show the message only if no card is visible
    noResults.hidden = visibleCount > 0;
    console.log("Visible cards:", visibleCount);
  });
});