'代码托管页的检出顶行和登录横幅'
from __future__ import annotations
lazy from pywebbridge.元素 import code,div,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from .代码托管页公共 import 样式模块

__all__=[]


class 代码托管页检出:
    '顶部检出行和未登录、不可用的横幅'
    def 点击_复制检出按钮(自身,事件:object|None=None):
        '复制工作树或项目路径'
        标签=自身.取检出标签()
        if 标签 is None:
            return
        自身.属性['页面能力'].写剪贴板(标签['path'])

    def 点击_恢复按钮(自身,事件:object|None=None):
        '恢复缺失的检出'
        回调=自身.属性.get('restore')
        if callable(回调):
            回调()

    def 检出描述(自身,标签:dict|None)->object|None:
        '缺省没有标签。工作树不可用时整行用警告色'
        if 标签 is None:
            return None
        行属性={'data-dsh-css':样式模块,'class':'checkout'}
        if 标签['missing']:
            行属性['data-missing']=''
        子=[
            span({'data-dsh-css':样式模块,'class':'checkoutBranch'},标签['name'] or '未在分支上'),
            span(
                {'data-dsh-css':样式模块,'class':'checkoutNote','title':标签['tooltip']},
                标签['kind'],
            ),
        ]
        if callable(自身.属性.get('copyPath')):
            复制文='复制工作树路径' if 标签['worktree'] else '复制项目目录路径'
            子.append(按钮(复制文,变体='ghost',尺寸='sm',按下=自身.点击_复制检出按钮))
        if 标签['missing'] and callable(自身.属性.get('restore')):
            子.append(按钮('恢复',变体='ghost',尺寸='sm',按下=自身.点击_恢复按钮))
        return div(行属性,*子)

    def 横幅描述(自身,状态:dict)->object|None:
        '未登录或不可用才有横幅'
        就绪=状态.get('readiness')
        if not isinstance(就绪,dict) or 就绪.get('state') in (None,'ready'):
            return None
        主机=''
        if isinstance(状态.get('repository'),dict):
            主机=状态['repository'].get('host') or ''
        if 就绪.get('state')=='signed-out':
            文='登录 '+主机+' 后才能显示变更请求状态'
        else:
            文='无法读取 '+主机+' 上的变更请求：'+(就绪.get('message') or '')
        子=[span({'data-dsh-css':样式模块,'class':''},文)]
        if 就绪.get('state')=='signed-out':
            子.append(code({'data-dsh-css':样式模块,'class':'bannerCommand'},'gh auth login'))
        return div({'data-dsh-css':样式模块,'class':'banner'},*子)
