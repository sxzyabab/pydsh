'环境分区里的工作目录行'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 具名图标
lazy from .样式_项目行 import 样式模块,所有样式

__all__=['项目行','项目行规格','样式模块','所有样式']

根路径模式=re.compile(r'^(?:[/\\]|[A-Za-z]:[/\\])$')
行尾分隔符=re.compile(r'[/\\]+$')
会话列表变了='session/list-changed'#会话列表适配层广播
工作区列表变了='workspaces/changed'#工作区注册表广播


@数据类(frozen=True)
class 项目行规格:
    '''工作目录行这一轮要画的东西。
    目标交给右键菜单，是目录种类加会话与绝对路径。
    '''
    会话标识:object
    路径:object
    展示:str
    目录名:str
    父目录:str
    目标:object


class 项目行(组件):
    '工作目录行，右键菜单与行尾菜单开目录菜单'
    __样式表__=所有样式
    必需份额=('会话面','工作区','宿主信息')
    __监听事件__=(会话列表变了,工作区列表变了)#会话列表或工作区列表变了就换自己

    def 渲染(自身)->object:
        '路径未知时只交空壳；否则名字、父路径与图标'
        属性=自身.属性
        if 'sessionId' not in 属性:
            raise ValueError('工作目录行缺少 sessionId')
        会话标识=属性['sessionId']
        快照=属性['会话面'].list.取快照()
        表=快照['byId']
        if 会话标识 not in 表:
            创建于=None
        else:
            摘要=表[会话标识]
            if 'cwd' not in 摘要 or 摘要['cwd'] == None:
                创建于=None
            else:
                创建于=摘要['cwd']
        工作区路径=None
        for 项 in 属性['工作区'].读列表().条目:
            if 会话标识 not in 项.会话标识:
                continue
            if 项.路径 is None:
                continue
            工作区路径=项.路径
            break
        事实=属性['宿主信息']
        if 'home' not in 事实 or 事实['home'] == None:
            家=None
        else:
            家=事实['home']
        路径=创建于
        if 路径 == None:
            路径=工作区路径
        if 路径 == None:
            return div({'style':'display:contents'})
        展示=工作区路径工具.缩写家目录路径(路径,家)
        拆=工作区路径工具.路径展示拆分(展示)
        名=拆['name']
        目录=拆['directory']
        父=目录 if 根路径模式.match(目录) else 行尾分隔符.sub('',目录)
        规格=项目行规格(
            会话标识=会话标识,路径=路径,展示=展示,目录名=名,父目录=父,
            目标={'kind':'directory','value':{'sessionId':会话标识,'path':路径}})
        文件夹子=[span({'class':'name','data-dsh-css':样式模块},
            text(规格.目录名))]
        if 规格.父目录!='':
            文件夹子.append(span({'class':'parent','data-dsh-css':样式模块},
                text(规格.父目录)))
        文件夹=span({
            'class':'folder',
            'data-dsh-css':样式模块,
            'tabIndex':0,
            'title':'工作目录'+'\n'+规格.展示,
        },*文件夹子)
        体=span({'data-row-part':'body'},
            span({'data-row-part':'icon','aria-hidden':'true'},
                具名图标.关文件夹16({})),
            span({'data-row-part':'content'},文件夹),
        )
        菜单=span({'data-row-part':'menu'})
        return div({'data-session-panel-row':'','data-session-panel-project':''},
            体,菜单)
