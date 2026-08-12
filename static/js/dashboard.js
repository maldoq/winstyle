document.addEventListener('DOMContentLoaded', function() {
    // ====================================================
    // 1. Gestion du formulaire d'ajout de client (AJAX)
    // ====================================================
    const form = document.getElementById('addClientForm');
    const submitBtn = document.getElementById('submitClientBtn');
    const spinner = document.getElementById('submitSpinner');

    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            submitBtn.disabled = true;
            spinner.classList.remove('d-none');

            const formData = new FormData(form);
            fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().catch(() => {
                        throw new Error('Erreur serveur');
                    });
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    showToast('Client ajouté avec succès', 'success');
                    setTimeout(() => location.reload(), 1500);
                } else {
                    const errors = data.errors || {};
                    for (let field in errors) {
                        const input = form.querySelector(`[name="${field}"]`);
                        if (input) {
                            input.classList.add('is-invalid');
                            const feedback = input.nextElementSibling;
                            if (feedback && feedback.classList.contains('invalid-feedback')) {
                                feedback.textContent = errors[field].join(' ');
                            }
                        }
                    }
                    submitBtn.disabled = false;
                    spinner.classList.add('d-none');
                }
            })
            .catch(error => {
                submitBtn.disabled = false;
                spinner.classList.add('d-none');
                showToast('Erreur: ' + error.message, 'danger');
            });
        });
    }

    // ====================================================
    // 2. Filtrage et tri
    // ====================================================
    const searchInput = document.getElementById('searchInput');
    const sortSelect = document.getElementById('sortSelect');
    const table = document.getElementById('clientTable');
    const resetFiltersBtn = document.getElementById('resetFilters');

    if (table) {
        const tbody = table.querySelector('tbody');
        const rows = tbody ? tbody.querySelectorAll('tr') : [];

        function filterAndSort() {
            const searchTerm = searchInput ? searchInput.value.toLowerCase() : '';
            const sortBy = sortSelect ? sortSelect.value : '-date_ajout';
            let visibleRows = [];

            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                const match = text.includes(searchTerm);
                row.style.display = match ? '' : 'none';
                if (match) visibleRows.push(row);
            });

            if (sortBy && visibleRows.length > 1) {
                const [field, order] = sortBy.startsWith('-') ? [sortBy.slice(1), -1] : [sortBy, 1];
                visibleRows.sort((a, b) => {
                    let aVal = a.querySelector(`td:nth-child(${getColIndex(field)})`)?.textContent.trim() || '';
                    let bVal = b.querySelector(`td:nth-child(${getColIndex(field)})`)?.textContent.trim() || '';
                    if (field === 'date_ajout') {
                        const parseDate = (str) => {
                            const parts = str.split('/');
                            return new Date(parts[2], parts[1] - 1, parts[0]);
                        };
                        aVal = parseDate(aVal);
                        bVal = parseDate(bVal);
                    }
                    if (aVal < bVal) return -1 * order;
                    if (aVal > bVal) return 1 * order;
                    return 0;
                });
                visibleRows.forEach(row => tbody.appendChild(row));
            }
        }

        function getColIndex(field) {
            const map = {
                'nom': 1,
                'prenoms': 2,
                'ecole': 3,
                'filiere': 4,
                'telephone': 5,
                'commande': 6,
                'lieu_livraison': 7,
                'date_ajout': 8
            };
            return map[field] || 0;
        }

        if (searchInput) searchInput.addEventListener('input', filterAndSort);
        if (sortSelect) sortSelect.addEventListener('change', filterAndSort);
        if (resetFiltersBtn) {
            resetFiltersBtn.addEventListener('click', function() {
                if (searchInput) searchInput.value = '';
                if (sortSelect) sortSelect.value = '-date_ajout';
                filterAndSort();
            });
        }
    }

    // ====================================================
    // 3. Affichage conditionnel des suppléments
    // ====================================================
    const commandeRadios = document.querySelectorAll('input[name="commande"]');
    const supplementsGroup = document.getElementById('supplementsGroup');
    if (commandeRadios.length && supplementsGroup) {
        commandeRadios.forEach(radio => {
            radio.addEventListener('change', function() {
                supplementsGroup.style.display = this.value === 'supplements' ? 'block' : 'none';
            });
        });
    }

    // ====================================================
    // 4. Gestion des nouvelles écoles (AJAX)
    // ====================================================
    const newEcoleBtn = document.getElementById('newEcoleBtn');
    const newEcoleGroup = document.getElementById('newEcoleGroup');
    const newEcoleInput = document.getElementById('newEcoleInput');
    const saveEcoleBtn = document.getElementById('saveEcoleBtn');
    const cancelEcoleBtn = document.getElementById('cancelEcoleBtn');
    const newEcoleError = document.getElementById('newEcoleError');

    if (newEcoleBtn && newEcoleGroup) {
        newEcoleBtn.addEventListener('click', function() {
            newEcoleGroup.style.display = 'block';
            newEcoleInput.focus();
        });

        if (cancelEcoleBtn) {
            cancelEcoleBtn.addEventListener('click', function() {
                newEcoleGroup.style.display = 'none';
                newEcoleInput.value = '';
                newEcoleError.textContent = '';
                newEcoleError.style.display = 'none';
            });
        }

        if (saveEcoleBtn) {
            saveEcoleBtn.addEventListener('click', function() {
                const nom = newEcoleInput.value.trim();
                if (!nom) {
                    newEcoleError.textContent = 'Veuillez saisir un nom.';
                    newEcoleError.style.display = 'block';
                    return;
                }

                const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
                fetch(ADD_ECOLE_URL, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                        'X-CSRFToken': csrf,
                        'X-Requested-With': 'XMLHttpRequest'
                    },
                    body: `nom=${encodeURIComponent(nom)}`
                })
                .then(response => {
                    if (!response.ok) {
                        return response.json().then(data => {
                            throw { status: response.status, data };
                        }).catch(() => {
                            throw new Error('Erreur serveur');
                        });
                    }
                    return response.json();
                })
                .then(data => {
                    if (data.success) {
                        const select = document.getElementById('id_ecole');
                        const option = document.createElement('option');
                        option.value = data.id;
                        option.textContent = data.nom;
                        select.appendChild(option);
                        select.value = data.id;
                        newEcoleGroup.style.display = 'none';
                        newEcoleInput.value = '';
                        newEcoleError.textContent = '';
                        newEcoleError.style.display = 'none';
                        showToast('École ajoutée avec succès', 'success');
                    } else {
                        const errorMsg = data.errors ? Object.values(data.errors).join(' ') : 'Erreur inconnue';
                        newEcoleError.textContent = errorMsg;
                        newEcoleError.style.display = 'block';
                    }
                })
                .catch(error => {
                    let errorMsg = 'Erreur réseau.';
                    if (error.status === 403) {
                        errorMsg = 'Vous n\'avez pas les droits pour ajouter une école.';
                    } else if (error.data && error.data.errors) {
                        errorMsg = Object.values(error.data.errors).join(' ');
                    } else if (error.message) {
                        errorMsg = error.message;
                    }
                    newEcoleError.textContent = errorMsg;
                    newEcoleError.style.display = 'block';
                });
            });
        }
    }

    // ====================================================
    // 5. Gestion des nouvelles filières (AJAX)
    // ====================================================
    const newFiliereBtn = document.getElementById('newFiliereBtn');
    const newFiliereGroup = document.getElementById('newFiliereGroup');
    const newFiliereInput = document.getElementById('newFiliereInput');
    const saveFiliereBtn = document.getElementById('saveFiliereBtn');
    const cancelFiliereBtn = document.getElementById('cancelFiliereBtn');
    const newFiliereError = document.getElementById('newFiliereError');

    if (newFiliereBtn && newFiliereGroup) {
        newFiliereBtn.addEventListener('click', function() {
            const ecoleSelect = document.getElementById('id_ecole');
            if (!ecoleSelect || !ecoleSelect.value) {
                showToast('Veuillez d\'abord sélectionner une école.', 'warning');
                return;
            }
            newFiliereGroup.style.display = 'block';
            newFiliereInput.focus();
        });

        if (cancelFiliereBtn) {
            cancelFiliereBtn.addEventListener('click', function() {
                newFiliereGroup.style.display = 'none';
                newFiliereInput.value = '';
                newFiliereError.textContent = '';
                newFiliereError.style.display = 'none';
            });
        }

        if (saveFiliereBtn) {
            saveFiliereBtn.addEventListener('click', function() {
                const nom = newFiliereInput.value.trim();
                const ecoleId = document.getElementById('id_ecole').value;
                if (!nom) {
                    newFiliereError.textContent = 'Veuillez saisir un nom.';
                    newFiliereError.style.display = 'block';
                    return;
                }
                if (!ecoleId) {
                    newFiliereError.textContent = 'Veuillez sélectionner une école.';
                    newFiliereError.style.display = 'block';
                    return;
                }

                const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
                fetch(ADD_FILIERE_URL, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded',
                        'X-CSRFToken': csrf,
                        'X-Requested-With': 'XMLHttpRequest'
                    },
                    body: `nom=${encodeURIComponent(nom)}&ecole_id=${encodeURIComponent(ecoleId)}`
                })
                .then(response => {
                    if (!response.ok) {
                        return response.json().then(data => {
                            throw { status: response.status, data };
                        }).catch(() => {
                            throw new Error('Erreur serveur');
                        });
                    }
                    return response.json();
                })
                .then(data => {
                    if (data.success) {
                        const select = document.getElementById('id_filiere');
                        const option = document.createElement('option');
                        option.value = data.id;
                        option.textContent = data.nom;
                        option.dataset.ecole = data.ecole_id;
                        select.appendChild(option);
                        select.value = data.id;
                        newFiliereGroup.style.display = 'none';
                        newFiliereInput.value = '';
                        newFiliereError.textContent = '';
                        newFiliereError.style.display = 'none';
                        showToast('Filière ajoutée avec succès', 'success');
                    } else {
                        const errorMsg = data.errors ? Object.values(data.errors).join(' ') : 'Erreur inconnue';
                        newFiliereError.textContent = errorMsg;
                        newFiliereError.style.display = 'block';
                    }
                })
                .catch(error => {
                    let errorMsg = 'Erreur réseau.';
                    if (error.status === 403) {
                        errorMsg = 'Vous n\'avez pas les droits pour ajouter une filière.';
                    } else if (error.data && error.data.errors) {
                        errorMsg = Object.values(error.data.errors).join(' ');
                    } else if (error.message) {
                        errorMsg = error.message;
                    }
                    newFiliereError.textContent = errorMsg;
                    newFiliereError.style.display = 'block';
                });
            });
        }
    }

    // ====================================================
    // 6. Filtrage des filières par école
    // ====================================================
    const ecoleSelect = document.getElementById('id_ecole');
    const filiereSelect = document.getElementById('id_filiere');

    if (ecoleSelect && filiereSelect) {
        ecoleSelect.addEventListener('change', function() {
            const selectedEcole = this.value;
            const options = filiereSelect.querySelectorAll('option');
            options.forEach(opt => {
                if (selectedEcole === '' || opt.dataset.ecole === selectedEcole) {
                    opt.style.display = '';
                } else {
                    opt.style.display = 'none';
                }
            });
            filiereSelect.value = '';
        });
        // Déclencher au chargement
        ecoleSelect.dispatchEvent(new Event('change'));
    }
});

// ====================================================
// 7. Toast
// ====================================================
function showToast(message, type) {
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0 show`;
    toast.role = 'alert';
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}