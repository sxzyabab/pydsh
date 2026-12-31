'一份交付文件的身份、侧栏预览和原生动作'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 文件类型分类,文件类型字形
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .已呈现 import 路径末段
lazy from .呈现打开 import 成功停留毫秒,成功淡出毫秒
lazy from .样式_产出清单 import 样式模块

__all__=['新建已呈现文件卡','已呈现文件卡','已呈现文件卡规格','读已呈现文件卡规格']

尾注=re.compile(r'\s*(?:\([^()]*\)|（[^（）]*）)\s*$')


@数据类(frozen=True)
class 已呈现文件卡规格:
    '''一张交付卡的只读形状。
    file 缺席、不是对象或路径为空白时整张卡缺席；
    phase 缺席表示还没请求过打开，说明文字由文件描述决定；
    host 的 fileManager 为真时用它，否则揭示按 directory；
    动作 缺席时不画动作槽。'''
    路径:str
    说明:str|None
    工作目录:str|None
    阶段:str|None
    文件管理器:str
    预览:object|None
    动作:object|None


def 读已呈现文件卡规格(属性:object)->已呈现文件卡规格|None:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    file 必须是 dict 且 path 是非空白字符串，否则返回 None。
    description 缺席或不是字符串时没有说明。
    cwd 缺席或不是字符串时路径按原样显示。
    host 不是 dict 时按没有桌面处理，fileManager 为真时用它，
    否则揭示一律按 directory。
    onPreview 缺席或为 None 时预览点不动。
    '''
    if type(属性) is not dict:
        raise TypeError('已呈现文件卡的份额必须是 dict')
    文件=属性.get('file')
    if type(文件) is not dict:
        return None
    路径=文件.get('path')
    if type(路径) is not str or len(路径.strip())==0:
        return None
    说明=None
    if 'description' in 文件:
        if type(文件['description']) is str:
            说明=文件['description']
    工作目录=None
    if 'cwd' in 属性 and type(属性['cwd']) is str:
        工作目录=属性['cwd']
    阶段=None
    if 'phase' in 属性 and type(属性['phase']) is str:
        阶段=属性['phase']
    管理器='directory'
    宿主=属性.get('host')
    if type(宿主) is dict:
        if 'fileManager' in 宿主 and 宿主['fileManager']:
            管理器=宿主['fileManager']
    预览=属性.get('onPreview')
    动作=属性.get('动作')
    return 已呈现文件卡规格(
        路径=路径,
        说明=说明,
        工作目录=工作目录,
        阶段=阶段,
        文件管理器=管理器,
        预览=预览,
        动作=动作,
    )


class 已呈现文件卡(div):
    '文件名、侧栏预览、状态和原生动作。整张卡是一次描述，不建节点'

    def __init__(自身,规格:已呈现文件卡规格):
        名称=路径末段(规格.路径)
        扩展=文件类型分类.文件扩展名(名称).upper()
        元数据=扩展 if 扩展 else '文件'
        #说明文字：还没打开时用文件描述，揭示走目录相关的三句话，其余按阶段
        if 规格.阶段 is None:
            状态文=元数据
            if 规格.说明 is not None:
                裁=尾注.sub('',规格.说明).strip()
                if 裁!='':
                    状态文=裁
        elif 规格.文件管理器=='directory' and 规格.阶段=='revealed':
            状态文='已请求打开所在文件夹'
        elif 规格.文件管理器=='directory' and 规格.阶段=='revealing':
            状态文='正在打开所在文件夹…'
        elif 规格.文件管理器=='directory' and 规格.阶段=='revealError':
            状态文='无法打开所在文件夹，请重试'
        elif 规格.阶段=='opening':
            状态文='正在打开…'
        elif 规格.阶段=='opened':
            状态文='已请求打开'
        elif 规格.阶段=='revealing':
            状态文='正在文件管理器中显示…'
        elif 规格.阶段=='revealed':
            状态文='已请求在文件管理器中显示'
        elif 规格.阶段=='error':
            状态文='打开失败，点击重试'
        elif 规格.阶段=='revealError':
            状态文='无法在文件管理器中显示，请重试'
        else:
            raise KeyError(规格.阶段)
        成功=规格.阶段=='opened' or 规格.阶段=='revealed'

        def 点击_预览按钮(事件:object=None):
            '在侧栏预览'
            if 规格.预览 is not None:
                规格.预览()

        预览=button({
            'data-dsh-css':样式模块,
            'class':'cardPreview',
            'type':'button',
            'title':工作区路径工具.解析工作区路径(规格.工作目录,规格.路径),
            'aria-label':'在侧边栏预览 '+str(规格.路径),
            '被点击时':点击_预览按钮,
        })
        描述属性={'data-presented-description':''}
        if 规格.阶段 is not None:
            描述属性['role']='status'
        if 规格.阶段 in ('error','revealError','nativeUnavailable'):
            描述属性['data-error']='true'
        次属性={}
        次样式=None
        if 成功:
            次属性['data-success']=''
            次样式={
                'animation-delay':str(成功停留毫秒)+'ms',
                'animation-duration':str(成功淡出毫秒)+'ms',
            }
        动作子=[]
        if 规格.动作 is not None:
            动作子.append(规格.动作)
        体=div({'data-dsh-css':样式模块,'class':'fileBody'},
            div({'data-dsh-css':样式模块,'class':'details'},
                span({'data-dsh-css':样式模块,'class':'fileName'},名称),
                span({'data-dsh-css':样式模块,'class':'description',**描述属性},
                    span({'data-dsh-css':样式模块,'class':'secondaryText',
                        **次属性},状态文,样式=次样式),
                    span({'data-dsh-css':样式模块,'class':'previewHint'},
                        '在侧边栏预览'))),
            div({'data-dsh-css':样式模块,'class':'actions'},*动作子))
        图标=span({'data-dsh-css':样式模块,'class':'fileIcon'},
            文件类型字形(路径=规格.路径,尺寸=20))
        super().__init__({'data-dsh-css':样式模块,'class':'file',
            'data-presented-file':''},预览,图标,体)


def 新建已呈现文件卡(属性:object)->已呈现文件卡|None:
    '一张交付卡；份额不合形状时没有卡'
    规格=读已呈现文件卡规格(属性)
    if 规格 is None:
        return None
    return 已呈现文件卡(规格)
