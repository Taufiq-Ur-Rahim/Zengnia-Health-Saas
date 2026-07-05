from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'analytics'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'analytics'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'analytics'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'analytics'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'analytics'
