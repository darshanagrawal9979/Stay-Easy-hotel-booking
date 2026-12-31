document.addEventListener("DOMContentLoaded", () => {
  const today = new Date();
  const toLocalDate = (date) => [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
  ].join("-");
  const minimumDate = toLocalDate(today);
  document.querySelectorAll("[data-date-min]").forEach((field) => {
    field.min = minimumDate;
  });
  document.querySelectorAll("[data-checkout]").forEach((field) => {
    const arrival = document.querySelector("#arrival, #check-in");
    const updateMinimum = () => {
      if (arrival && arrival.value) {
        const nextDay = new Date(`${arrival.value}T00:00:00`);
        nextDay.setDate(nextDay.getDate() + 1);
        field.min = toLocalDate(nextDay);
      } else {
        field.min = minimumDate;
      }
    };
    arrival?.addEventListener("change", updateMinimum);
    updateMinimum();
  });

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const payButton = document.querySelector("#pay-button");
  if (payButton) {
    payButton.addEventListener("click", () => {
      if (!window.Razorpay) {
        window.alert("Payment service is unavailable. Please try again shortly.");
        return;
      }
      const checkout = new window.Razorpay({
        key: payButton.dataset.key,
        order_id: payButton.dataset.order,
        name: "StayEase",
        description: "Hotel booking",
        prefill: { name: payButton.dataset.name, email: payButton.dataset.email },
        theme: { color: "#123b32" },
        handler: (response) => {
          const form = document.querySelector("#payment-verification");
          form.elements.razorpay_payment_id.value = response.razorpay_payment_id;
          form.elements.razorpay_order_id.value = response.razorpay_order_id;
          form.elements.razorpay_signature.value = response.razorpay_signature;
          form.submit();
        },
      });
      checkout.open();
    });
  }
});
