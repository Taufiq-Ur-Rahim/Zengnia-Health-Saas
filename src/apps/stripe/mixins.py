from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'stripe'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'stripe'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'stripe'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'stripe'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'stripe'
