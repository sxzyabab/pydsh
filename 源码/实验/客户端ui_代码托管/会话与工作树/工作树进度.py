'输入框上方的工作树创建卡片，以及工作树被删掉之后的卡片'
from __future__ import annotations
lazy from pywebbridge.元素 import div,li,ol,p,section,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..会话与工作树.来源 import 面板变了
lazy from ..样式_工作树进度 import 所有样式,样式模块

__all__=['工作树进度']


class 备注段(p):
    '工作树卡片里的一行说明'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'data-dsh-css':样式模块,'class':'note'},文本)


class 工作树进度(组件):
    '创建、失败、停止，或工作树缺失时才出现'
    __样式表__=所有样式
    必需份额=('面板',)
    __监听事件__=(面板变了,)#任一会话面板变化后刷新，读自己这一份

    def 取状态(自身)->dict|None:
        '面板没到或还没状态时 None'
        快照=自身.属性['面板'].读快照()
        if not isinstance(快照,dict) or not isinstance(快照.get('state'),dict):
            return None
        return 快照['state']

    def 要画(自身,状态:dict|None)->bool:
        '创建、失败、缺失或恢复任一在场才有卡片'
        if 状态 is None:
            return False
        工作树=状态.get('worktree') or {}
        return (工作树.get('creation') is not None or 工作树.get('failure') is not None
            or 工作树.get('missing') is not None or 工作树.get('restoration') is not None)

    def 挂钮(自身,变体:str,文案:str,回调名:str)->object:
        '动作按钮回调里再读当前份额'
        def 点击_动作按钮(事件:object|None=None):
            '调用当前动作'
            回调=自身.属性.get(回调名)
            if callable(回调):
                回调()
        return 按钮(文案,变体=变体,尺寸='sm',按下=点击_动作按钮)

    def 渲染(自身)->object:
        '按创建、失败、缺失、恢复四种状态各写一段'
        #四种都不在场就藏起
        状态=自身.取状态()
        表={'data-dsh-css':样式模块,'class':'dock'}
        if 自身.要画(状态) is False:
            表['hidden']=''
            return div(表)

        #标题按缺失、失败、创建取，有分支就跟在后面
        工作树=状态.get('worktree') or {}
        创建=工作树.get('creation')
        失败=工作树.get('failure')
        缺失=工作树.get('missing')
        恢复=工作树.get('restoration')
        已建=工作树.get('created') if isinstance(工作树.get('created'),dict) else None
        if 缺失 is not None or 恢复 is not None:
            题='正在恢复工作树' if 恢复 is not None else '工作树不可用'
        elif 失败 is not None and 创建 is None:
            题='创建工作树失败'
        else:
            题='正在创建工作树'
        头子=[span({'data-dsh-css':样式模块,'class':'title'},题)]
        分支=None
        if isinstance(创建,dict):
            分支=创建.get('branch')
        elif isinstance(失败,dict):
            分支=失败.get('branch')
        elif 已建 is not None:
            分支=已建.get('branch')
        if isinstance(分支,str):
            头子.append(span({'data-dsh-css':样式模块,'class':'branch'},分支))
        卡片子=[div({'data-dsh-css':样式模块,'class':'header'},*头子)]

        #创建或恢复时按阶段标两步
        if isinstance(创建,dict) or isinstance(恢复,dict):
            进行=创建 if isinstance(创建,dict) else 恢复
            阶段=进行.get('phase')
            步子=[]
            步对=(
                ('prepare','创建分支' if isinstance(创建,dict) else '准备工作树'),
                ('checkout','检出文件'),
            )
            for 步骤名,文案键 in 步对:
                步属性={'data-dsh-css':样式模块,'class':'step'}
                if 阶段==步骤名:
                    步属性['data-state']='running'
                elif 步骤名=='prepare' and 阶段=='checkout':
                    步属性['data-state']='done'
                步子.append(li(步属性,文案键))
            卡片子.append(ol({'data-dsh-css':样式模块,'class':'steps'},*步子))

        #失败原因、缺失说明和等待文案按在场状态补上
        if isinstance(失败,dict) and 失败.get('message') and 创建 is None:
            卡片子.append(p({'data-dsh-css':样式模块,'class':'error'},'原因 '+失败['message']))
        if 缺失 is not None and 已建 is not None:
            支名=已建['branch']
            if 缺失.get('branchExists') is None:
                说明文='工作树恢复尚未完成，暂时无法确认分支 '+str(支名)+' 的状态。请排除恢复错误后重试，或在项目目录继续'
            elif 缺失.get('branchExists') is False:
                说明文='分支 '+str(支名)+' 也已删除。恢复时会从创建时的提交重建分支，之后的提交和未提交的修改无法恢复'
            else:
                说明文='可以在原位置恢复分支 '+str(支名)+' 的工作树。删除前未提交的修改无法恢复'
            卡片子.append(备注段(说明文))
        if 工作树.get('waiting') is not None:
            等待文='消息会在工作树建好后发送' if 工作树.get('waiting')=='creation' else '恢复工作树或在项目目录继续后，消息会接着发送'
            卡片子.append(备注段(等待文))

        #底部只挂当前状态用得上的动作
        动作=[]
        if isinstance(创建,dict) and 创建.get('held'):
            动作.append(自身.挂钮('ghost','取消','stop'))
        if 失败 is not None and 创建 is None and 工作树.get('waiting')=='creation':
            动作.append(自身.挂钮('primary','重试','retry'))
            动作.append(自身.挂钮('ghost','不使用工作树','withdraw'))
        if 缺失 is not None:
            动作.append(自身.挂钮('primary','恢复工作树','restore'))
            动作.append(自身.挂钮('ghost','在项目目录继续','leave'))
        卡片子.append(div(
            {'data-dsh-css':样式模块,'class':'footer'},
            div({'data-dsh-css':样式模块,'class':'actions'},*动作),
        ))
        return div(表,section({'data-dsh-css':样式模块,'class':'card'},*卡片子))
