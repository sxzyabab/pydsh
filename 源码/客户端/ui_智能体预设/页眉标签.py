'会话页眉上只读的预设名'
from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from . import 会话读取
lazy from . import 预设名册
lazy from .样式_预设标签 import 样式模块,所有样式

__all__=[
    '样式模块标识','样式模块','所有样式','标签提示','预设标签',
    '会话列表变了','名册快照变了',
]

样式模块标识='预设标签样式'

会话列表变了='session/list-changed'#会话列表源换值后广播
名册快照变了='agent-preset/roster-changed'#名册存储换值后广播

标签提示='这场会话使用的预设'


class 预设标签(组件):
    '会话页眉上的预设名。会话没有预设记录时不画'
    必需份额=('名册存储','会话面')
    __样式表__=所有样式
    __监听事件__=(会话列表变了,名册快照变了)

    def 取预设标识(自身)->str:
        '这一场会话在列表里的预设投影。不在列表里时是空串'
        会话表=自身.属性['会话面'].list.取快照()
        行=会话表['byId'].get(自身.属性.get('会话标识')) if isinstance(会话表,dict) else None
        return 会话读取.会话读取工具.会话预设(行)

    def 读说明(自身,标识:str)->str:
        '悬停说明。名册里有这一份就用它的说明'
        说明=标签提示
        if 标识=='':
            return 说明
        名册快照=自身.属性['名册存储'].读快照()
        预设条目=预设名册.预设名册工具.取预设条目(名册快照,标识)
        if 预设条目 is not None:
            条目说明=预设名册.预设名册工具.取预设展示(预设条目).说明
            if 条目说明 is not None:
                说明=条目说明
        return 说明

    def 渲染(自身)->object:
        '有预设记录才画出图标和名字。名册没读到时先显示标识'
        标识=自身.取预设标识()
        if 标识=='':
            return span({'style':'display:contents'})
        名称=标识
        名册快照=自身.属性['名册存储'].读快照()
        预设条目=预设名册.预设名册工具.取预设条目(名册快照,标识)
        if 预设条目 is not None:
            名称=预设名册.预设名册工具.取预设展示(预设条目).名称
        图标=具名图标.智能体预设16({'size':14,'class':'icon'})
        图标.属性['data-dsh-css']=样式模块
        #名称是预设作者写的，字符串直接交出去会被桥按 html 解析
        return span({'class':'label','data-dsh-css':样式模块,'title':自身.读说明(标识)},
            图标,text(名称))
