from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'telepharmacy'
    subscription_type = 'telepharmacy'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'telepharmacy'
    subscription_type = 'telepharmacy'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'telepharmacy'
    subscription_type = 'telepharmacy'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'telepharmacy'
    subscription_type = 'telepharmacy'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'telepharmacy'
    subscription_type = 'telepharmacy'
