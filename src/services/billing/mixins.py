from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'billing'
    subscription_type = 'billing'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'billing'
    subscription_type = 'billing'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'billing'
    subscription_type = 'billing'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'billing'
    subscription_type = 'billing'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'billing'
    subscription_type = 'billing'
