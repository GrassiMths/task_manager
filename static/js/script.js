// Script para melhorar a experiência do usuário
document.addEventListener("DOMContentLoaded", function () {
  // Auto-dismiss alerts after 5 seconds
  const alerts = document.querySelectorAll(".alert");
  alerts.forEach((alert) => {
    setTimeout(() => {
      const bsAlert = new bootstrap.Alert(alert);
      bsAlert.close();
    }, 5000);
  });

  // Confirmação para exclusões
  const deleteButtons = document.querySelectorAll('a[onclick*="confirm"]');
  deleteButtons.forEach((button) => {
    button.addEventListener("click", function (e) {
      if (!confirm("Tem certeza que deseja excluir este item?")) {
        e.preventDefault();
      }
    });
  });

  // Validação de formulários
  const forms = document.querySelectorAll("form");
  forms.forEach((form) => {
    form.addEventListener("submit", function (e) {
      const requiredFields = form.querySelectorAll("[required]");
      let valid = true;

      requiredFields.forEach((field) => {
        if (!field.value.trim()) {
          valid = false;
          field.classList.add("is-invalid");
        } else {
          field.classList.remove("is-invalid");
        }
      });

      if (!valid) {
        e.preventDefault();
        // Mostrar mensagem de erro
        if (!form.querySelector(".alert-danger")) {
          const errorDiv = document.createElement("div");
          errorDiv.className = "alert alert-danger mt-3";
          errorDiv.textContent =
            "Por favor, preencha todos os campos obrigatórios.";
          form.appendChild(errorDiv);
        }
      }
    });
  });
});
