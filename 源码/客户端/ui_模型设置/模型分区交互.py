'模型分区页的交互块：编辑开关、添加方式与删除确认'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .存储 import 已写入,就绪阶段
lazy from .模型设置规格 import 编辑目标

__all__=['模型分区交互']


class 模型分区交互:
    '模型分区页的交互块。靠混入拼进 模型分区，不带状态'

    def 点击_重试按钮(自身,事件:object=None):
        '再拉一次目录'
        自身.属性['控制器'].加载()

    def 计算点编辑回调(自身,目标:编辑目标,开着:bool)->可调用:
        '一次只开一张卡'
        def 点击_编辑按钮(事件:object=None):
            '点击_编辑按钮'
            if 开着 is not True:
                if isinstance(自身.属性['控制器'].存储.读快照().阶段,就绪阶段) is not True:
                    return
            自身.已保存=None
            自身.添加开=False
            if 开着 is True:
                自身.编辑中=None
            else:
                自身.编辑中=目标
            自身.刷新()
        return 点击_编辑按钮

    def 计算点删除回调(自身,目标:编辑目标)->可调用:
        '打开删除确认'
        def 点击_删除按钮(事件:object=None):
            '点击_删除按钮'
            if isinstance(自身.属性['控制器'].存储.读快照().阶段,就绪阶段) is not True:
                return
            自身.已保存=None
            自身.删除失败=None
            自身.删除目标=目标
            自身.刷新()
        return 点击_删除按钮

    def 点击_添加按钮(自身,事件:object=None):
        '打开添加卡，目录还有空位就先显示目录'
        规格=自身.重读规格()
        if isinstance(自身.属性['控制器'].存储.读快照().阶段,就绪阶段) is not True:
            return
        最初='custom'
        if 规格.目录提供 is True and len(规格.可添加)>0:
            最初='catalog'
        自身.已保存=None
        if len(规格.可添加)>0:
            自身.编辑中=编辑目标.从行(规格.可添加[0].提供方行)
        else:
            自身.编辑中=None
        自身.添加方式=最初
        自身.已访问=set([最初])
        自身.添加开=True
        自身.刷新()

    def 改选(自身,事件:object):
        '换一个还没配置的目录提供方'
        规格=自身.重读规格()
        选中=None
        for 候选 in 规格.可添加:
            if 候选.提供方行.条目.提供方==事件.target.value:
                选中=候选
                break
        if 选中 is None:
            return
        自身.编辑中=编辑目标.从行(选中.提供方行)
        自身.刷新()

    def 切换添加方式(自身,下一:str):
        '记住来过的方式，草稿都留着'
        自身.添加方式=下一
        自身.已访问.add(下一)
        自身.刷新()

    def 计算切添加方式回调(自身,取值:str)->可调用:
        '一颗页签的点击回调。点击时只改这一种方式'
        def 点击(_事件:object=None):
            '切到这一种添加方式'
            自身.切换添加方式(取值)
        return 点击

    def 计算关装卡回调(自身,目标:编辑目标)->可调用:
        '装卡关掉后这一会话改回普通行'
        def 关(已变:object):
            '记下已关，不碰旁边还开着的草稿'
            自身.已关装卡.add(目标.提供方)
            if 已变 is True:
                自身.属性['控制器'].加载()
                自身.已保存=目标
            自身.刷新()
        return 关

    def 计算关编辑回调(自身,目标:编辑目标)->可调用:
        '行编辑或目录添加关掉。有变更就等刷新后再报已保存'
        def 关(已变:object):
            '先收卡，再按是否写过决定要不要公告'
            自身.关添加()
            if 已变 is True:
                自身.属性['控制器'].加载()
                自身.已保存=目标
            自身.刷新()
        return 关

    def 关自定义(自身,已变:object):
        '自定义卡关掉。创建成功就重拉目录'
        自身.关添加()
        if 已变 is True:
            自身.属性['控制器'].加载()
        自身.刷新()

    def 关添加(自身):
        '关掉添加卡，并丢掉它的编辑器'
        自身.编辑中=None
        自身.添加开=False
        自身.目录忙=False
        自身.自定义忙=False
        自身.已访问=set()

    def 目录忙变(自身,忙:object):
        '目录卡在写或在问端点。没变就不再画'
        新=忙 is True
        if 自身.目录忙==新:
            return
        自身.目录忙=新
        自身.刷新()

    def 自定义忙变(自身,忙:object):
        '自定义卡在写或在问端点。没变就不再画'
        新=忙 is True
        if 自身.自定义忙==新:
            return
        自身.自定义忙=新
        自身.刷新()

    def 关删除(自身):
        '删除在飞时不关'
        if 自身.删除中 is True:
            return
        自身.删除目标=None
        自身.删除失败=None
        自身.刷新()

    def 确认删除(自身):
        '先卸托管凭据，再 unset 档案'
        目标=自身.删除目标
        if 目标 is None or 自身.删除中 is True:
            return
        自身.删除中=True
        自身.删除失败=None
        自身.刷新()
        操作=自身.规格.操作
        失败=None
        if 目标.凭据引用 != None:
            失败=操作.卸凭据(目标.凭据引用)
        if 失败 is None:
            写出=操作.写设置(
                目标.设置命名空间,
                [{'op':'unset','path':list(目标.设置路径)}],
                None,
            )
            if type(写出) is not 已写入:
                失败=写出.消息
            else:
                自身.属性['控制器'].加载()
        自身.删除中=False
        if 失败 is not None:
            自身.删除失败=失败
        else:
            自身.删除目标=None
        自身.刷新()
