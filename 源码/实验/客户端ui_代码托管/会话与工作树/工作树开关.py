'新会话那一行右端的新建工作树选项'
from __future__ import annotations
lazy from pywebbridge.元素 import div,input,label,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..会话与工作树.来源 import 面板变了
lazy from ..样式_工作树开关 import 所有样式,样式模块

__all__=['工作树开关']


class 工作树开关(组件):
    '不在检出里时藏起来。勾选后基准分支可以选'
    __样式表__=所有样式
    必需份额=('面板',)
    __监听事件__=(面板变了,)#任一会话面板变化后刷新，读自己这一份

    def 取状态(自身)->dict|None:
        '检出已就绪才返回状态，否则 None'
        快照=自身.属性['面板'].读快照()
        状态=None if not isinstance(快照,dict) else 快照.get('state')
        if not isinstance(状态,dict):
            return None
        if (状态.get('checkout') or {}).get('state')!='ready':
            return None
        return 状态

    def 渲染(自身)->object:
        '一行开关，后面跟着当前或基准分支。不在检出里就整行藏起'
        状态=自身.取状态()
        表={'data-dsh-css':样式模块,'class':'root'}
        if 状态 is None:
            表['hidden']=''
            return div(表)
        #从工作树请求读出勾选、基准和能否点击
        工作树=状态.get('worktree') or {}
        检出=状态['checkout']['checkout']
        勾选=工作树.get('request') is not None
        阻挡=工作树.get('blocker')
        可编辑=工作树.get('editable') is True
        当前=检出.get('branch')
        基准=None
        if isinstance(工作树.get('request'),dict):
            基准=工作树['request'].get('from')
        显示=基准 if 勾选 and 基准 is not None else 当前
        禁用=阻挡 is not None or (not 可编辑 and not 勾选)

        def 改(事件:object|None=None):
            '勾上就请求，取消勾选就撤回。勾选状态以页面为准'
            if 事件 is not None and 事件.target.checked:
                请求=自身.属性.get('request')
                if callable(请求):
                    请求(检出.get('branch'))
            else:
                取消=自身.属性.get('cancel')
                if callable(取消):
                    取消()

        #拼开关，三种阻挡各写一句 title
        勾选框=input({
            'type':'checkbox','class':'checkbox','data-dsh-css':样式模块,
            'checked':勾选,'disabled':禁用,
            '已变更时':改,
        })
        开关属性={'data-dsh-css':样式模块,'class':'toggle'}
        if 禁用:
            开关属性['data-disabled']=''
        if 阻挡=='outside-writable-root':
            开关属性['title']='这个工作区的 Git 数据不在可写目录中（例如工作区本身就是工作树），暂不支持使用工作树'
        elif 阻挡=='read-only':
            开关属性['title']='只读模式下无法使用工作树'
        else:
            开关属性['title']='在独立的工作树中运行本会话：发送后基于所选分支新建分支，修改和提交不影响项目目录'

        #勾选后显示基准分支，否则显示当前
        if 显示 is None:
            分支名=span(
                {'data-dsh-css':样式模块,'class':'current'},
                '未在分支上 · '+(检出.get('commit') or ''),
            )
        else:
            分支文='基于 '+str(显示) if 勾选 else 显示
            分支名=span({
                'data-dsh-css':样式模块,'class':'current',
                'title':'当前分支：'+str(显示),
            },分支文)
        return div(表,
            label(开关属性,勾选框,span({},'新建工作树')),
            分支名,
        )
