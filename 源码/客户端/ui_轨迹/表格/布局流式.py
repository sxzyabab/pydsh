'把变化中的 in-flight 助手格接到已定稿布局上'
from __future__ import annotations
lazy from ..支撑.轨迹记录 import 账本组,账本轮次
lazy from ..支撑.轨迹节点 import 轨迹快照,助手流式
lazy from .布局生成 import 轨迹布局生成,轨迹布局输入

__all__=['流式布局']


class 流式布局:
    '把这一轮流式格按组标题并进已定稿布局'
    @staticmethod
    def 追加(轮次列:tuple,流式:助手流式|None,最后下标:int)->tuple:
        '把变化中的 in-flight 助手格接到已定稿布局上'
        if 流式 is None:
            return 轮次列
        部分=轨迹布局生成.派生(轨迹布局输入(快照=轨迹快照(流式=流式)))
        if len(部分)==0:
            return 轮次列
        流过=流式布局.右移(部分[0],最后下标)
        位=流式布局.找轮次(轮次列,流过.回合)
        if 位 is None:
            return tuple(轮次列)+(流过,)
        当前=轮次列[位]
        更新=list(轮次列)
        更新[位]=账本轮次(回合=当前.回合,组列=流式布局.并组(当前.组列,流过.组列))
        return tuple(更新)

    @staticmethod
    def 右移(轮次:账本轮次,偏移:int)->账本轮次:
        '整轮格序号右移，接在已定稿布局之后'
        组列=[]
        for 组 in 轮次.组列:
            组列.append(账本组(
                标题=组.标题,
                格列=tuple(格.换序号(格.序号+偏移) for 格 in 组.格列),
            ))
        return 账本轮次(回合=轮次.回合,组列=tuple(组列))

    @staticmethod
    def 找轮次(轮次列:tuple|list,回合:object)->int|None:
        '同一回合在已定稿布局里的位置；没有则 None'
        for 位,轮次 in enumerate(轮次列):
            if 轮次.回合==回合:
                return 位
        return None

    @staticmethod
    def 找组(组列:tuple|list,标题:str)->int|None:
        '按标题找组的位置；没有则 None'
        for 位,组 in enumerate(组列):
            if 组.标题==标题:
                return 位
        return None

    @staticmethod
    def 并组(旧组列:tuple,流组列:tuple)->tuple:
        '同标题的组并在一起，流式调用盖过已定稿的同名调用'
        组列=list(旧组列)
        for 流组 in 流组列:
            位=流式布局.找组(组列,流组.标题)
            if 位 is None:
                组列.append(流组)
                continue
            旧组=组列[位]
            流式调用=set(格.调用标识 for 格 in 流组.格列 if 格.调用标识 is not None)
            留下=[格 for 格 in 旧组.格列 if not 格.只请求 and (格.调用标识 is None or 格.调用标识 not in 流式调用)]
            组列[位]=账本组(标题=流组.标题,格列=tuple(留下)+流组.格列)
        return tuple(组列)
