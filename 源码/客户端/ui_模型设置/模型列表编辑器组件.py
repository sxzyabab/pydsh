'pi-ai 档案上的模型列表，以及向端点询问可用模型'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.值 import 解析数据类,字段
if 仅类型检查:
    from .模型推理强度 import 推理条目
lazy from .模型设置规格 import 目录结果,模型列表规格,上下文窗口提示,最大输出提示
lazy from .存储 import 探询找到,探询被拒
lazy from .模型表行 import 模型草稿,模型行数据,模型表编辑,容量文本工具
lazy from .模型列表编辑器渲染 import 模型列表

__all__=['模型列表编辑']


@解析数据类(错误=ValueError)
class 目录输入表:
    '目录探询结果里每个模型标识的输入类型。表里没有的标识表示目录没给'
    条目:tuple=字段(默认值=())

    @classmethod
    def 从目录模型(类,目录模型:object)->目录输入表:
        '把端点的原始模型字典收成标识到输入类型的表。缺标识的项跳过'
        if 目录模型 is None:
            return 类.解析({'条目':[]})
        条目=[]
        for 项 in 目录模型:
            if type(项) is not dict or 'id' not in 项:
                continue
            输入=None
            if 'inputModalities' in 项:
                值=项['inputModalities']
                if type(值) is list or type(值) is tuple:
                    输入=tuple(值)
            条目.append((项['id'],输入))
        return 类.解析({'条目':list(条目)})

    def 取(自身,标识:str)->tuple|None:
        '这个模型的输入类型。目录没给时是 None'
        for 键,输入 in 自身.条目:
            if 键==标识:
                return 输入
        return None


class 模型列表编辑:
    '''pi-ai 目录的挑选、展开与候选。
    不是组件：目录长在持有它的那张卡里，卡一刷新就按这里的状态把整块重画。'''

    def __init__(自身,刷新:可调用):
        '本地挑选、展开和键入都留在这一份状态上'
        自身.刷新=刷新#开合与候选变化只换这一块，由持有它的卡重画
        自身.属性=None#这一轮画过的份额。候选对话框不在卡的重画路径上，只能读它
        自身.表=模型表编辑(刷新)
        自身.忙=False
        自身.失败=None
        自身.继承目录=None
        自身.已读键=None
        自身.候选=None
        自身.已选=set()
        自身.查询=''

    def 新建列表节(自身,属性:dict)->模型列表:
        '记下这一轮的份额，交出目录整棵'
        自身.属性=属性
        return 模型列表(自身,模型列表规格.从原始(属性))

    def 规格(自身)->模型列表规格:
        '这一轮的份额。候选与回调不在卡的重画路径上，只能读它'
        return 模型列表规格.从原始(自身.属性)

    def 读目录(自身,规格:模型列表规格):
        '已安装提供方的目录不走端点。提供方变了才再问'
        提供方=规格.目录提供方
        探询=规格.探询
        if 提供方 == None:
            自身.继承目录=None
            自身.已读键=None
            return
        键=(提供方,探询.设置命名空间)
        if 自身.已读键==键:
            return
        应答=规格.操作.探询模型(探询.设置命名空间,{'provider':提供方})
        if type(应答) is 探询找到:
            自身.继承目录=目录结果(提供方=提供方,模型=应答.模型)
            自身.失败=None
        else:
            自身.继承目录=目录结果(提供方=提供方)
            自身.失败=应答.消息
        自身.已读键=键

    def 目录模型(自身,规格:模型列表规格)->tuple|None:
        '已探询到的目录模型。提供方对不上时没有'
        目录=自身.继承目录
        if 目录 is None:
            return None
        if 目录.提供方!=规格.目录提供方:
            return None
        return 目录.模型

    def 输入类型表(自身,目录模型:object)->目录输入表:
        '按模型标识读出目录里的输入类型'
        return 目录输入表.从目录模型(目录模型)

    def 计算行属性(自身,规格:模型列表规格,行:模型行数据,序号:int)->dict:
        '一行的份额。目录里的输入类型是这一行的继承值'
        目录模型=自身.目录模型(规格)
        输入类型=自身.输入类型表(目录模型)
        标识=行.文本('id')
        回退=输入类型.取(标识)
        if 回退 is None:
            回退=规格.默认输入
        return {
            'model':行,
            'position':序号+1,
            'inputField':'input',
            'inputFallback':回退,
            'inputLoading':规格.目录提供方 != None and 目录模型 is None,
            'reasoningLevels':规格.推理档位,
            'expanded':自身.表.展开(序号),
            'disabled':规格.禁用,
            'contextWindow':{
                'value':自身.表.容量文本(序号,行,'contextWindow'),
                'placeholder':上下文窗口提示,
                'onChange':自身.造改容量(序号,'contextWindow'),
            },
            'maxTokens':{
                'value':自身.表.容量文本(序号,行,'maxTokens'),
                'placeholder':最大输出提示,
                'onChange':自身.造改容量(序号,'maxTokens'),
            },
            'onFieldChange':自身.造改字段(序号),
            'onInputChange':自身.造改输入(序号),
            'onReasoningChange':自身.造改推理(序号),
            'onToggle':自身.造切换(序号),
            'onRemove':自身.造移除(序号),
        }

    def 计算勾属性(自身,标识:object)->dict:
        '一颗候选复选框。只有选中时才写 checked'
        属性={'type':'checkbox','已变更时':自身.造勾选(标识)}
        if 标识 in 自身.已选:
            属性['checked']=True
        return 属性

    def 补丁(自身,下标:int,改动:dict):
        '替换一行里的若干字段，空值从行里拿掉'
        规格=自身.规格()
        草稿=规格.模型列表
        行=草稿.取(下标)
        if 行 is not None:
            下一=行
            for 键,值 in 改动.items():
                if 值 is None or 值=='':
                    下一=下一.删(键)
                else:
                    下一=下一.设(键,值)
            草稿=草稿.换行(下标,下一)
        规格.变更(草稿)
        自身.刷新()

    def 造改容量(自身,下标:int,字段:str)->可调用:
        '记下原文并解析写进行'
        def 改容量(文本:str):
            '收到键入原文'
            自身.表.记容量(下标,字段,文本)
            自身.补丁(下标,{字段:容量文本工具.解析(文本)})
        return 改容量

    def 造改字段(自身,下标:int)->可调用:
        '清空的可选字段从档案里拿掉'
        def 改字段(字段名:str,取值:object):
            '写入一个字段'
            自身.补丁(下标,{字段名:取值})
        return 改字段

    def 造改输入(自身,下标:int)->可调用:
        '整行替换，保留这一行以外的模型'
        def 改输入(已选:tuple):
            '收到新的输入类型'
            规格=自身.规格()
            行=规格.模型列表.取(下标)
            if 行 is None:
                return
            规格.变更(规格.模型列表.换行(下标,行.写输入类型('input',已选)))
            自身.刷新()
        return 改输入

    def 造改推理(自身,下标:int)->可调用:
        '写入或去掉 reasoningEfforts'
        def 改推理(条目:推理条目|None):
            '收到新的推理档位'
            规格=自身.规格()
            行=规格.模型列表.取(下标)
            if 行 is None:
                return
            if 条目 is None:
                规格.变更(规格.模型列表.换行(下标,行.删('reasoningEfforts')))
            else:
                规格.变更(规格.模型列表.换行(
                    下标,行.设('reasoningEfforts',条目.成字典())))
            自身.刷新()
        return 改推理

    def 造切换(自身,下标:int)->可调用:
        '开着就收，收着就开'
        def 切换():
            '点模型选项'
            自身.表.切换展开(下标)
        return 切换

    def 造移除(自身,下标:int)->可调用:
        '删行，展开与缓冲跟着行号走'
        def 移除():
            '点删除模型'
            规格=自身.规格()
            规格.变更(规格.模型列表.删行(下标))
            自身.表.行删后移(下标)
            自身.刷新()
        return 移除

    def 点击_恢复按钮(自身,事件:object=None):
        '回到继承，清掉本列表的展开和缓冲'
        自身.表.重置()
        规格=自身.规格()
        if 规格.重置 is not None:
            规格.重置()

    def 点击_添加按钮(自身,事件:object=None):
        '末尾加一行空标识'
        规格=自身.规格()
        规格.变更(规格.模型列表.加行(模型行数据.空行()))

    def 点击_选择按钮(自身,事件:object=None):
        '按表单上现在的端点、协议和密钥去问'
        规格=自身.规格()
        自身.忙=True
        自身.失败=None
        自身.刷新()
        探询=规格.探询
        应答=规格.操作.探询模型(探询.设置命名空间,探询.成请求())
        自身.忙=False
        if type(应答) is 探询被拒:
            自身.失败=应答.消息
            自身.刷新()
            return
        找到=应答.模型
        if 规格.目录提供方 != None:
            自身.继承目录=目录结果(提供方=规格.目录提供方,模型=找到)
            自身.已读键=(规格.目录提供方,探询.设置命名空间)
        #一个都没列出就要求手动添加。目录里还没有的默认勾上
        if len(找到)==0:
            自身.失败='该提供商没有列出任何模型，请手动添加。'
            自身.刷新()
            return
        已知=规格.模型列表.标识集()
        自身.查询=''
        自身.候选=找到
        自身.已选=set()
        for 项 in 找到:
            if type(项) is not dict or 'id' not in 项:
                continue
            if 项['id'] not in 已知:
                自身.已选.add(项['id'])
        自身.刷新()

    def 可见候选(自身)->tuple:
        '按查询过滤后的候选'
        候选=自身.候选
        if 候选 is None:
            return ()
        查询=自身.查询.strip().lower()
        if len(查询)==0:
            return 候选
        可见=[]
        for 项 in 候选:
            if type(项) is not dict:
                continue
            标识=项['id'] if 'id' in 项 else None
            名称=项['name'] if 'name' in 项 else None
            中标识=type(标识) is str and 查询 in 标识.lower()
            中名称=type(名称) is str and 查询 in 名称.lower()
            if 中标识 or 中名称:
                可见.append(项)
        return tuple(可见)

    def 全选着(自身,可见:tuple)->bool:
        '可见项是否已经全选'
        if len(可见)==0:
            return False
        for 项 in 可见:
            标识=项['id'] if 'id' in 项 else None
            if 标识 not in 自身.已选:
                return False
        return True

    def 改查询(自身,事件:object):
        '过滤候选。候选区每轮重建，这里只记词'
        自身.查询=事件.target.value

    def 切可见(自身,事件:object=None):
        '可见的全选或全部取消'
        可见=自身.可见候选()
        if 自身.全选着(可见) is True:
            自身.已选=set()
        else:
            下一=set(自身.已选)
            for 项 in 可见:
                下一.add(项['id'] if 'id' in 项 else None)
            自身.已选=下一
        自身.刷新()

    def 关候选(自身):
        '清掉候选和勾选'
        自身.候选=None
        自身.已选=set()
        自身.查询=''
        自身.刷新()

    def 造勾选(自身,标识:object)->可调用:
        '有就去掉，没有就加上'
        def 处理勾选(勾:object):
            '收到勾选态'
            if 标识 in 自身.已选:
                自身.已选.remove(标识)
            else:
                自身.已选.add(标识)
            自身.刷新()
        return 处理勾选

    def 采纳候选(自身,事件:object=None):
        '已有行保留用户改过的容量'
        候选=自身.候选
        if 候选 is None:
            return
        规格=自身.规格()
        草稿=规格.模型列表
        按标识={}
        顺序=[]
        for 行 in 草稿.行列:
            标识=行.文本('id')
            按标识[标识]=行
            顺序.append(标识)
        for 项 in 候选:
            if type(项) is not dict:
                continue
            标识=项['id'] if 'id' in 项 else None
            if 标识 not in 自身.已选:
                continue
            if 标识 in 按标识:
                continue
            新=模型行数据.空行(标识)
            名称=项['name'] if 'name' in 项 else None
            if 名称 != None:
                新=新.设('name',名称)
            窗口=项['contextWindow'] if 'contextWindow' in 项 else None
            if 窗口 != None:
                新=新.设('contextWindow',窗口)
            上限=项['maxTokens'] if 'maxTokens' in 项 else None
            if 上限 != None:
                新=新.设('maxTokens',上限)
            输入=项['inputModalities'] if 'inputModalities' in 项 else None
            if 输入 != None:
                新=新.设('input',list(输入))
            按标识[标识]=新
            顺序.append(标识)
        行列=[]
        for 标识 in 顺序:
            行列.append(按标识[标识])
        自身.候选=None
        自身.已选=set()
        自身.查询=''
        规格.变更(模型草稿(行列=tuple(行列)))
