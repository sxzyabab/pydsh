'历史 /team 回执：失败原样保留，成功只显示摘要，多行结果才可展开'
from __future__ import annotations
lazy from pywebbridge.元素 import div,pre,span,text
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 具名图标
lazy from .槽位 import 对话变了
lazy from .样式_命令回执 import 样式模块,所有样式

__all__=['团队命令回执']


class 团队命令回执(组件):
    'conversation.chat.commandview 的 team 条目。多行输出或错误才可展开'
    __样式表__=所有样式
    __监听事件__=(对话变了,)#结局写在命令节点的同一份聊天快照里

    def __init__(自身,属性:dict):
        '展开态留在实例上'
        super().__init__(属性)
        自身.展开=False

    def 读结局(自身)->object:
        '这一轮命令的结局与正文。结局缺席表示还在执行'
        节点=自身.属性.get('node')
        记录=节点 if isinstance(节点,dict) else {}
        return 记录.get('outcome')

    def 渲染(自身)->object:
        '图标、标题、摘要，展开时接正文'
        结局=自身.读结局()
        正文=None
        if isinstance(结局,dict) and isinstance(结局.get('text'),str):
            正文=结局['text']
        出错=isinstance(结局,dict) and 结局.get('kind')=='error'
        可展=正文 is not None and (出错 is True or '\n' in 正文)
        摘要='执行中'
        if isinstance(结局,dict):
            if 出错 is True:
                摘要='执行失败'
                if 正文 is not None and 正文.strip()!='':
                    摘要='执行失败：'+正文.strip().split('\n')[0]
            elif 正文 is not None and 正文.strip()!='':
                摘要=正文
            else:
                摘要='已完成'
        摘要属性={'class':'summary','data-dsh-css':样式模块}
        if 出错 is True:
            摘要属性['data-error']=''
        行属性={'class':'row','data-dsh-css':样式模块}
        if 可展 is True:
            行属性['role']='button'
            行属性['tabIndex']=0
            行属性['aria-expanded']='true' if 自身.展开 is True else 'false'
            行属性['被点击时']=自身.切换
        块=[]
        if isinstance(结局,dict) is not True:
            块.append(span({'class':'visuallyHidden','data-dsh-css':样式模块,
                'role':'status'},text('运行中')))
        块.append(div(行属性,
            span({'class':'leading','data-dsh-css':样式模块,'aria-hidden':'true'},
                具名图标.智能体预设16({'size':14})),
            span({'class':'title','data-dsh-css':样式模块},text('智能体团队协作')),
            span({'class':'separator','data-dsh-css':样式模块,'aria-hidden':'true'}),
            span(摘要属性,text(摘要)),
        ))
        if 可展 is True and 自身.展开 is True:
            体属性={'class':'body','data-dsh-css':样式模块}
            if 出错 is True:
                体属性['data-error']=''
            块.append(pre(体属性,text(正文)))
        return div({'class':'root','data-dsh-css':样式模块},*块)

    def 切换(自身,_事件:object=None):
        '再点一次收起'
        自身.展开=not 自身.展开
        自身.刷新()
