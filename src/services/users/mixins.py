from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'users'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'users'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'users'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'users'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'users'
