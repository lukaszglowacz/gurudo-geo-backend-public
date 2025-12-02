from rest_framework import serializers
from .models import Subscription
from django.utils import timezone


class SubscriptionSerializer(serializers.ModelSerializer):
    # Dynamiczne pole zwracające nazwę planu (np. trial / monthly)
    plan = serializers.SerializerMethodField()

    # Pole informujące, ile dni pozostało do końca triala
    trial_end_in_days = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        # Wszystkie kluczowe pola subskrypcji, również pomocnicze
        fields = [
            "id",
            "user",
            "stripe_subscription_id",
            "stripe_customer_id",
            "status",
            "trial_end_date",
            "end_date",
            "start_date",
            "active",
            "pending_cancel",
            "extra_users_count",
            "suspended_due_to_payment_failure",
            "suspension_date",
            "plan",
            "trial_end_in_days",
        ]

    def get_plan(self, obj):
        """
        Zwraca nazwę planu na podstawie statusu subskrypcji.
        W ten sposób frontend otrzymuje ujednoliconą wartość (trial / monthly),
        niezależnie od logiki statusów Stripe.
        """
        return "trial" if obj.status == "trialing" else "monthly"

    def get_trial_end_in_days(self, obj):
        """
        Zwraca liczbę dni pozostałych do końca triala,
        korzystając z metody pomocniczej w modelu.
        """
        return obj.trial_days_left()
