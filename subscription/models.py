from django.db import models
from django.conf import settings
from django.utils import timezone


class Subscription(models.Model):
    # Możliwe statusy subskrypcji — mapują bezpośrednio na stany Stripe
    STATUS_CHOICES = [
        ("active", "Active"),       # aktywna subskrypcja
        ("past_due", "Past Due"),   # zaległa płatność (Stripe zgłasza problem)
        ("canceled", "Canceled"),   # anulowana subskrypcja
        ("trialing", "Trialing"),   # okres testowy
    ]

    # Użytkownik (pracodawca) przypisany do subskrypcji – jeden do jednego
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    # Id subskrypcji Stripe — klucz do synchronizacji stanu
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True)

    # Customer ID w Stripe — wymagany do checkoutów i aktualizacji subskrypcji
    stripe_customer_id = models.CharField(max_length=255, blank=True, null=True)

    # Obecny status subskrypcji
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="trialing")

    # Data końca okresu testowego (Stripe → trial_end timestamp)
    trial_end_date = models.DateTimeField(null=True, blank=True)

    # Data zakończenia subskrypcji (jeśli została anulowana lub wygasła)
    end_date = models.DateTimeField(null=True, blank=True)

    # Data rozpoczęcia subskrypcji
    start_date = models.DateTimeField(default=timezone.now)

    # Flaga aktywności – zachowana dla kompatybilności z kodem (może dublować status)
    active = models.BooleanField(default=True)

    # Czy zaplanowano anulowanie na koniec okresu rozliczeniowego
    pending_cancel = models.BooleanField(default=False)

    # Dodatkowe sloty użytkowników (poza główną licencją)
    extra_users_count = models.PositiveIntegerField(default=0)

    # Czy subskrypcja została zawieszona z powodu błędu płatności
    suspended_due_to_payment_failure = models.BooleanField(default=False)

    # Data zawieszenia (jeśli wystąpiło)
    suspension_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        # Wygodna prezentacja subskrypcji w panelu admina
        return f"{self.user.email} — {self.status}"

    def is_active(self):
        """
        Metoda pomocnicza sprawdzająca czy użytkownik ma dostęp do aplikacji.
        Logika: jeśli jest zawieszenie → blokujemy.
        W przeciwnym razie aktywne są statusy: active, trialing.
        """
        if self.suspended_due_to_payment_failure:
            return False
        return self.status in ["active", "trialing"]

    def is_trial(self):
        """
        Zwraca True, jeśli użytkownik jest w okresie testowym.
        """
        return self.status == "trialing"

    def trial_days_left(self):
        """
        Zwraca liczbę dni pozostałych do końca triala (minimum 0).
        """
        if self.trial_end_date:
            delta = self.trial_end_date - timezone.now()
            return max(delta.days, 0)
        return 0
