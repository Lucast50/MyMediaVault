// ============================================================
//  MyMediaVault — main.js
//  Compartido por catalogo.html y media-detail.html
// ============================================================

// ===== Estado global (filtros + búsqueda) =====
let currentType = 'all';
let currentQuery = '';

// ===== Lógica central de filtros/búsqueda =====
function applyFilters(cards) {
  cards.forEach(function (card) {
    const type = card.dataset.type || '';
    const titleEl = card.querySelector('h3');
    const title = titleEl ? titleEl.textContent.toLowerCase() : '';

    const matchType = currentType === 'all' || type === currentType;
    const matchText = currentQuery === '' || title.includes(currentQuery);

    const match = matchType && matchText;
    card.classList.toggle('is-hidden', !match);
  });
}

// ===== Arranque: catálogo (filtros + buscador) =====
function initCatalog() {
  const filterButtons = document.querySelectorAll('.filter-btn');
  const cards = document.querySelectorAll('.media-card-link');
  const searchForm = document.querySelector('#search-form');
  const searchInput = document.querySelector('#search-input');

  // Si esta página no tiene cards (ej. media-detail), salimos en silencio.
  if (!cards.length) {
    return;
  }

  // Filtros por tipo (Todos / Libros / Películas / Videojuegos)
  filterButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      currentType = btn.dataset.filter || 'all';

      filterButtons.forEach(function (b) {
        b.classList.remove('active');
      });
      btn.classList.add('active');

      applyFilters(cards);
    });
  });

  // Buscador
  if (searchForm && searchInput) {
    searchForm.addEventListener('submit', function (event) {
      event.preventDefault();
      currentQuery = (searchInput.value || '').trim().toLowerCase();
      applyFilters(cards);
    });
  }

  // Estado inicial
  applyFilters(cards);
}

// ===== Referencias al DOM de media-detail =====
// El <script> va con `defer`, así que el DOM ya existe cuando esto corre.
// En catalogo.html estos querySelector devuelven null (y no pasa nada).
const btnWrite = document.querySelector('#btn-write-review');
const reviewDialog = document.querySelector('#review-dialog');
const reviewForm = document.querySelector('#review-form');
const btnCancel = document.querySelector('#btn-cancel-review');
const reviewsList = document.querySelector('#reviews-list');
const reviewsTitle = document.querySelector('#reviews-title');

const inputUser = document.querySelector('#review-user');
const inputScore = document.querySelector('#review-score');
const inputText = document.querySelector('#review-text');
const inputRecommend = document.querySelector('#review-recommend');

// ===== Construir una card de reseña en el DOM =====
function createReviewCard(data) {
  const article = document.createElement('article');
  article.className = 'review-card';

  const recommendText = data.recommend ? 'Recomendado' : 'No Recomendado';
  const recommendClass = data.recommend ? 'is-yes' : 'is-no';
  const stars = starsFromScore(Number(data.score));

  // Plantilla vacía; los textos se rellenan con textContent (evita XSS).
  article.innerHTML = `
    <div class="review-header">
      <h3 class="review-user"></h3>
      <div class="review-rating">
        <span class="stars"></span>
        <span class="score"></span>
      </div>
    </div>
    <p class="review-text"></p>
    <p class="review-recommend ${recommendClass}"></p>
  `;

  article.querySelector('.review-user').textContent = data.user;
  article.querySelector('.stars').textContent = stars;
  article.querySelector('.score').textContent = data.score;
  article.querySelector('.review-text').textContent = data.text;
  article.querySelector('.review-recommend').textContent = recommendText;

  return article;
}

// ===== Convierte un puntaje 1–10 a estrellas (5 máx) =====
function starsFromScore(score) {
  const n = Math.max(0, Math.min(5, Math.round(score / 2)));
  return '★'.repeat(n) + '☆'.repeat(5 - n);
}

// ===== Actualiza el título "Reseñas (N)" =====
function updateReviewsCount() {
  if (!reviewsList || !reviewsTitle) return;
  const n = reviewsList.querySelectorAll('.review-card').length;
  reviewsTitle.textContent = `Reseñas (${n})`;
}

// ===== Ocultar el formulario y limpiar sus campos =====
function closeReviewForm() {
  reviewDialog.close(); // si ya estaba cerrado, no hace nada
}

// ===== Arranque: formulario "Escribir reseña" =====
function initReviewForm() {
  // Feature detection: si esta página no tiene el form, salimos en silencio.
  // Esto protege a catalogo.html, que comparte este mismo main.js.
  if (!btnWrite || !reviewForm || !reviewDialog) return;

  // Botón "Escribir Reseña" → abre el modal
  btnWrite.addEventListener('click', function () {
    reviewDialog.showModal();
  });

  // Botón "Cancelar" → cierra el modal
  btnCancel.addEventListener('click', function () {
    closeReviewForm();
  });

  // Click en el fondo oscuro (backdrop) también cierra.
  // Como el contenido vive dentro de .review-dialog-body, los clicks
  // adentro del cartel apuntan a otro elemento y no lo cierran.
  reviewDialog.addEventListener('click', function (event) {
    if (event.target === reviewDialog) {
      reviewDialog.close();
    }
  });

  // Sin importar cómo se cerró (Cancelar, Escape, backdrop o Publicar),
  // el formulario queda limpio para la próxima vez.
  reviewDialog.addEventListener('close', function () {
    reviewForm.reset();
  });

  // Submit del formulario → leer, validar, crear card, contar, cerrar
 
}

// ===== ÚNICO punto de arranque =====
document.addEventListener('DOMContentLoaded', function () {
  initCatalog();    // filtros + buscador (sale quieta si no hay cards)
  initReviewForm(); // formulario de reseña (sale quieto si no hay form)
});
