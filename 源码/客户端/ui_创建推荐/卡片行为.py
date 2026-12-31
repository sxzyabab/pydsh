'创建卡片的编号、份额派生与动作执行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from .解析 import 解析数据,解析详情

__all__=['卡片行为']

编号={'n':0}


def 下一编号(前缀:str)->str:
    '这一张卡片上的控件标识'
    编号['n']=编号['n']+1
    return 前缀+'-'+str(编号['n'])


class 卡片行为:
    '份额派生与动作执行。混入 页面卡片正文，不带状态'

    def 设选中(自身,位置值:object):
        '改位置。菜单展开状态归卡片，选中后一并收起'
        自身.选中=位置值
        自身.位置展开=False
        自身.刷新()

    def 点击_位置锚(自身,事件:object=None):
        '开关位置菜单'
        自身.位置展开=not 自身.位置展开
        自身.刷新()

    def 点击_信息按钮(自身,事件:object=None):
        '打开或收起消耗说明。收起时记住'
        下一=not 自身.当前说明开()
        自身.信息=下一
        if not 下一:
            自身.属性['收回说明']()
        自身.刷新()

    def 改自定义(自身,事件:object):
        '手写位置。这里不刷新：整棵换自己会把正在输入的框连同焦点一起换掉'
        自身.自定义=事件.target.value

    def 当前说明开(自身)->bool:
        '用户没动过时：还能创建且没记住已读，就展开'
        if 自身.信息 is not None:
            return 自身.信息
        return 自身.可创建() and not 自身.已记住()

    def 已记住(自身)->bool:
        '这个浏览器已经收起过说明'
        return 自身.属性['说明存储'].读快照() is True

    def 可创建(自身)->bool:
        '还没开始，或取消、失败、中断、未确认，才提供创建'
        决定=自身.属性.get('decision')
        if 决定 is None:
            return True
        阶段=决定.get('phase') if isinstance(决定,dict) else None
        return 阶段 in ('cancelled','failed','interrupted','unconfirmed')

    def 执行动词(自身,动词:str):
        '失败时把这一句错误话留在实例上。回执丢失不等于这次失败'
        # 创建和忽略先收起说明
        自身.待定=动词
        自身.错误=None
        if 动词 in ('create','dismiss'):
            自身.属性['收回说明']()
            自身.信息=False
        放置={'slot':自身.当前槽()}
        if 自身.当前自定义()=='custom':
            放置['customLocation']=自身.当前手写().strip()
        载荷=放置 if 动词 in ('create','dismiss') else None
        try:
            结果=自身.属性['act'](动词,载荷)
            # 拒绝原因留在这张卡片上
            if 结果 is None:
                自身.错误='暂时无法确认结果，请重新连接并查看卡片状态后再重试'
            elif isinstance(结果,dict) and 结果.get('status') in ('refused','unconfirmed'):
                原因=结果.get('reason')
                if 原因=='access-denied':
                    自身.错误='当前连接没有修改插件的权限'
                elif 原因=='not-live-root':
                    自身.错误='请打开原会话后使用这张卡片'
                elif 原因=='closing':
                    自身.错误='创建插件正在停止，请等待重新加载后再试'
                elif 原因=='invalid-location':
                    自身.错误='请选择位置，或填写不超过 1,000 字的位置说明'
                elif 原因=='read-only':
                    自身.错误='当前会话为只读模式，创建页面需要切换权限预设'
                elif 原因=='source-missing':
                    自身.错误='页面文件已不在，需要重新提案'
                elif 原因=='unknown':
                    自身.错误='这条推荐已不可用'
                else:
                    自身.错误='暂时无法执行，请到插件页面查看'
        except Exception as 执行异常:#连接断了，只知道回执没回来
            执行异常=None
            自身.错误='暂时无法确认结果，请重新连接并查看卡片状态后再重试'
        自身.待定=None
        自身.刷新()

    def 当前数据(自身)->dict|None:
        '已记录数据。解析失败就当没有'
        决定=自身.属性.get('decision')
        if not isinstance(决定,dict):
            return None
        return 解析数据(决定.get('data'))

    def 当前详情(自身)->dict|None:
        '提案详情。不合法就整张只留摘要'
        提案=自身.属性.get('proposal')
        if not isinstance(提案,dict):
            return None
        return 解析详情(提案.get('details'))

    def 当前槽(自身)->object|None:
        '选了预设就用预设。否则用已记录或提案里的槽'
        if 自身.选中 is not None and 自身.选中!='custom':
            return 自身.选中
        数据=自身.当前数据()
        if isinstance(数据,dict):
            return 数据.get('slot')
        详情=自身.当前详情()
        if isinstance(详情,dict):
            return 详情.get('slot')
        return None

    def 当前自定义(自身)->object|None:
        '用户选过就用选择。已记录自定义说明时是 custom'
        if 自身.选中 is not None:
            return 自身.选中
        数据=自身.当前数据()
        if isinstance(数据,dict) and 数据.get('customLocation') is not None:
            return 'custom'
        return 自身.当前槽()

    def 当前手写(自身)->str:
        '草稿优先，否则用已记录的自定义说明'
        if 自身.自定义 is not None:
            return 自身.自定义
        数据=自身.当前数据()
        if isinstance(数据,dict) and isinstance(数据.get('customLocation'),str):
            return 数据['customLocation']
        return ''

    def 点击_动作按钮(自身,动词:str)->可调用:
        '按钮点击入口'

        def 点击_动作项(事件:object=None):
            '跑这一动词'
            自身.执行动词(动词)

        return 点击_动作项
