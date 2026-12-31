'模型设置页：提供方行、一次一张编辑卡、添加和删除确认'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_基础界面组件 import 组件
if 仅类型检查:
    from .存储 import 模型设置状态,提供方行规格,提供方条目,命名空间视图
lazy from .模型设置规格 import 模型分区规格,编辑目标
lazy from .存储 import 模型设置变了,失败阶段,就绪阶段,空闲阶段
lazy from .提供方编辑器组件 import 提供方编辑器
lazy from .自定义提供方卡片 import 自定义提供方卡片
lazy from .模型分区渲染 import 模型分区渲染
lazy from .模型分区交互 import 模型分区交互
lazy from .编辑器页脚 import 模型分区样式
__all__=['模型分区']


class 模型分区(模型分区渲染,模型分区交互,组件):
    '模型设置页：提供方行、一次一张编辑卡、添加和删除确认'
    __样式表__=模型分区样式
    __监听事件__=(模型设置变了,)

    def __init__(自身,属性:dict):
        '只存本地视图状态，不建节点'
        super().__init__(属性)
        自身.规格=模型分区规格()
        自身.编辑中=None
        自身.添加开=False
        自身.添加方式='catalog'
        自身.已访问=set()
        自身.目录忙=False
        自身.自定义忙=False
        自身.删除目标=None
        自身.删除中=False
        自身.删除失败=None
        自身.已保存=None
        自身.已关装卡=set()
        自身.曾就绪=False
        自身.添加编号='models-add-'+str(id(自身))
        自身.重读规格()

    def 重读规格(自身)->模型分区规格:
        '让存储就绪，再把这一轮的规格算出来。渲染与子组件读同一份'
        快照=自身.快照()
        if 快照 is None:
            自身.规格=模型分区规格()
        else:
            if isinstance(快照.阶段,空闲阶段):
                自身.属性['控制器'].加载()
                快照=自身.快照()
            自身.规格=模型分区规格.从原始(自身.属性,快照)
        if isinstance(自身.规格.阶段,就绪阶段):
            自身.曾就绪=True
        elif isinstance(自身.规格.阶段,失败阶段):
            自身.曾就绪=False
        return 自身.规格

    def 快照(自身)->模型设置状态|None:
        '模型页的存储快照。没有控制器时没有快照'
        if '控制器' not in 自身.属性:
            return None
        return 自身.属性['控制器'].存储.读快照()

    def 子组件(自身)->tuple:
        '这一轮要出现的编辑卡与自定义卡。删除确认与分段都长在描述树里'
        规格=自身.重读规格()
        声明=[]
        装卡=自身.装卡目标(规格)
        if 装卡 != None:
            声明.append(('装-'+装卡[0].提供方,提供方编辑器,装卡[1]))
        编辑=自身.编辑卡目标(规格)
        if 编辑 != None:
            声明.append(('编辑卡',提供方编辑器,编辑[1]))
        if 自身.添加开 is True and 规格.自定义提供 is True:
            声明.append(('自定义卡',自定义提供方卡片,自身.计算自定义属性()))
        return tuple(声明)

    def 装卡目标(自身,规格:模型分区规格)->tuple|None:
        '(目标, 份额) 或 None。没有可用提供方时首行只要一张装卡'
        for 行 in 规格.已配置:
            目标=编辑目标.从行(行)
            命名空间=规格.命名空间(目标.设置命名空间)
            if 命名空间 == None:
                continue
            if 自身.需要装(规格,行) is not True:
                continue
            if 行.条目.提供方 in 自身.已关装卡:
                continue
            return (目标,自身.计算装属性(行,目标,命名空间))
        return None

    def 编辑卡目标(自身,规格:模型分区规格)->tuple|None:
        '(目标, 份额) 或 None。一次只开一张卡'
        if 自身.添加开 is True:
            草稿=自身.草稿目标(规格)
            if 草稿 == None:
                return None
            行=规格.找行(草稿.提供方)
            命名空间=规格.命名空间(草稿.设置命名空间)
            if 行 == None or 命名空间 == None:
                return None
            目录挂=自身.添加方式=='catalog' or 'catalog' in 自身.已访问
            if 目录挂 is not True:
                return None
            return (草稿,自身.计算目录属性(行,草稿,命名空间))
        if 自身.编辑中 == None:
            return None
        目标=自身.编辑中
        行=规格.找行(目标.提供方)
        命名空间=规格.命名空间(目标.设置命名空间)
        if 行 == None or 命名空间 == None:
            return None
        return (目标,自身.计算编辑器属性(行,目标,命名空间))

    def 草稿目标(自身,规格:模型分区规格)->编辑目标|None:
        '添加卡里当前的提供方与命名空间'
        if 自身.编辑中 != None:
            命名空间=规格.命名空间(自身.编辑中.设置命名空间)
            if 命名空间 != None:
                return 自身.编辑中
        if len(规格.可添加)>0:
            return 编辑目标.从行(规格.可添加[0].提供方行)
        return None

    def 条目对外(自身,条目:提供方条目)->dict:
        '交给槽位业主的提供方事实。键与上游目录条目一致'
        显示名=条目.显示名
        原文=条目.原文
        if type(原文) is dict and 'displayName' in 原文:
            显示名=原文['displayName']
        对外={
            'provider':条目.提供方,
            'displayName':显示名,
            'settingsNs':条目.设置命名空间,
            'settingsPath':list(条目.设置路径),
            'active':条目.活跃,
        }
        if 条目.声明 is True:
            对外['declared']=True
        if 条目.默认基址 != None:
            对外['defaultBaseURL']=条目.默认基址
        if 条目.基址环境 != None:
            对外['baseURLEnv']=条目.基址环境
        if 条目.原生认证 != None:
            对外['nativeAuth']=条目.原生认证
        if 条目.错误 != None:
            对外['error']=条目.错误
        return 对外
