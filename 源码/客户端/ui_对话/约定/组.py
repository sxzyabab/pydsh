from __future__ import annotations

__all__=['组协议工具']


class 组协议工具:
    '''分组视图协议的载荷构造。
    这些字典是视图构建器与组存储之间的跨包契约，键由协议定，不换形态。'''

    @staticmethod
    def 节点引用(键:object,组分:object=None)->dict:
        '整节点或渲染器拥有的节点局部'
        项={'kind':'node','key':键}
        if 组分 is not None:
            项['groupPart']=组分
        return 项

    @staticmethod
    def 组引用(键:object)->dict:
        '根列表对独立观察分组的引用'
        return {'kind':'group','key':键}

    @staticmethod
    def 组快照(键:object,数据:object,成员列表:object)->dict:
        '不可变分组数据及其有序、非嵌套节点引用'
        return {'key':键,'data':数据,'members':成员列表}

    @staticmethod
    def 节点变更(当前:object,先前:object=None)->dict:
        '一次更新前后目标已处理的节点值'
        return {'previous':先前,'current':当前}

    @staticmethod
    def 组节点位置(回合:object,先前:object,其后:object)->dict:
        '所属回合及目标可见节点序中的紧邻'
        return {'turn':回合,'previous':先前,'next':其后}

