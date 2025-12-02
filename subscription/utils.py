from django.utils import timezone
from .models import Subscription

def update_or_create_subscription_record(user, stripe_subscription):
    """
    Tworzy lub aktualizuje rekord subskrypcji na podstawie danych ze Stripe.
    - Pobiera daty z obiektu `stripe_subscription`
    - Konwertuje timestampy na datetime
    - Uaktualnia pola subskrypcji w Django
    """
    trial_end = stripe_subscription.get('trial_end')
    ended_at_ts = stripe_subscription.get("ended_at")

    # Konwersja trial_end (timestamp) -> datetime timezone-aware
    trial_end_date = (
        timezone.datetime.fromtimestamp(trial_end, timezone.utc)
        if trial_end else None
    )

    # Jeśli Stripe zwraca ended_at, używamy go jako end_date.
    # W przeciwnym razie ustawiamy end_date na koniec bieżącego okresu rozliczeniowego.
    end_date = (
        timezone.datetime.fromtimestamp(ended_at_ts, timezone.utc)
        if ended_at_ts else
        timezone.datetime.fromtimestamp(stripe_subscription['current_period_end'], timezone.utc)
    )

    # Konwersja startu okresu subskrypcji
    start_date = timezone.datetime.fromtimestamp(
        stripe_subscription['current_period_start'], timezone.utc
    )

    # Aktualizujemy lub tworzymy rekord subskrypcji
    subscription, _ = Subscription.objects.update_or_create(
        user=user,
        defaults={
            'stripe_subscription_id': stripe_subscription['id'],
            'stripe_customer_id': stripe_subscription['customer'],
            'status': stripe_subscription['status'],
            'start_date': start_date,
            'end_date': end_date,
            'trial_end_date': trial_end_date,
            # Subskrypcja jest aktywna, jeśli jej status znajduje się w tych wartościach
            'active': stripe_subscription['status'] in ['active', 'trialing', 'past_due'],
            # Czy użytkownik wypowiedział subskrypcję na koniec okresu
            'pending_cancel': stripe_subscription.get('cancel_at_period_end', False),
        }
    )

    return subscription


def has_any_subscription(user):
    """
    Sprawdza, czy użytkownik ma jakąkolwiek subskrypcję (niezależnie od jej statusu).
    """
    return Subscription.objects.filter(user=user).exists()


def has_active_subscription(user):
    """
    Sprawdza, czy użytkownik ma aktywną subskrypcję.
    """
    try:
        subscription = Subscription.objects.get(user=user)
        return subscription.is_active()
    except Subscription.DoesNotExist:
        return False


def has_cancelled_with_ended_at(user):
    """
    Sprawdza, czy użytkownik posiada zakończoną subskrypcję, która ma ustawiony end_date.
    (czyli Stripe zakończył subskrypcję w przeszłości)
    """
    try:
        subscription = Subscription.objects.get(user=user)
        return (
            subscription.status == 'canceled' and
            subscription.end_date is not None
        )
    except Subscription.DoesNotExist:
        return False
