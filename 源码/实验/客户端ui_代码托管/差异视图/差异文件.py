'变更视图里的一个文件'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,p,section,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from .文件标签 import 文件标签
lazy from .差异行 import 配对分栏行,切开文本行,切出差异段,统计画出的行数,判断块吻合
lazy from ..骨架.代码选取 import 判断代码侧,读取代码选区
lazy from ..评审.评审 import 选择评审行
lazy from ..样式_变更页 import 所有样式,样式模块

__all__=['差异文件']

大文件行数=1000


class 行号格(span):
    '差异格里的一个行号'
    def __init__(自身,文本:str):
        '空侧给空串'
        super().__init__({'data-dsh-css':样式模块,'class':'number'},文本)


class 代码文字(span):
    '一格差异文本。行号挂在附加属性上'
    def __init__(自身,文本:str,附加属性:dict|None=None):
        '附加属性由格或行给出'
        属性={'data-dsh-css':样式模块,'class':'text','data-review-code':''}
        if 附加属性 is not None:
            属性.update(附加属性)
        super().__init__(属性,文本)


def 徽标文(文件:dict)->tuple:
    '新增、删除、重命名、未提交。顺序和原来一致'
    表=[]
    if 文件['status']=='added':
        表.append('新文件')
    elif 文件['status']=='deleted':
        表.append('已删除')
    elif 文件['status']=='renamed' and 文件.get('previousPath'):
        表.append('由 '+str(文件['previousPath'])+' 重命名')
    if 文件.get('untracked'):
        表.append('未提交')
    return tuple(表)


class 差异文件(组件):
    '文件名在前。超过一千行先收成一条，点开才画'
    __样式表__=所有样式
    需要页面能力=True#复制路径要用剪贴板

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与展开、间隙、强制三份本地状态'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=合并.get('open') is not False
        自身.间隙=set()
        自身.强制=False
        自身.选中侧=None
        自身.行表=None#展开过的未变更行，由本实例自己读回并留着

    def 取文件(自身)->dict:
        '这一轮的文件'
        return 自身.属性['file']

    def 点击_文件头(自身,事件:object|None=None):
        '展开或收起这个文件'
        自身.展开=not 自身.展开
        自身.刷新()

    def 点击_复制按钮(自身,事件:object|None=None):
        '复制路径'
        自身.属性['页面能力'].写剪贴板(自身.取文件()['path'])

    def 点击_强制按钮(自身,事件:object|None=None):
        '点开大文件'
        自身.强制=True
        自身.刷新()

    def 读行表(自身):
        '取这一轮的新侧文本并切开。块对不上就当作还没读'
        加载=自身.属性.get('loadText')
        if not callable(加载):
            return
        文本=加载(自身.取文件()['path'])
        if not isinstance(文本,str):
            return
        行表=切开文本行(文本)
        if 判断块吻合(行表,自身.取文件()['hunks']):
            自身.行表=行表

    def 点击_间隙(自身,序号:int):
        '从新侧展开这一段未变更行。行文本由本实例读回，不往上交'
        自身.间隙.add(序号)
        if 自身.行表 is None:
            自身.读行表()
        自身.刷新()

    def 按下(自身,事件:object|None=None):
        '记下起始侧'
        目标=None if 事件 is None else 事件.target
        自身.选中侧=判断代码侧(事件.currentTarget,目标)

    def 松开(自身,事件:object|None=None):
        '划选结束后，同一侧的连续行可以评论'
        if 自身.选中侧 is None:
            return
        选区=读取代码选区(事件.currentTarget,自身.选中侧)
        回调=自身.属性.get('onSelect')
        if 选区 is None or not callable(回调):
            return
        评论=选择评审行(自身.取文件(),选区['side'],选区['from'],选区['to'])
        if 评论 is not None:
            回调(评论)

    def 子组件(自身)->tuple:
        '文件名与目录'
        文件=自身.取文件()
        return (('标签',文件标签,{
            'path':文件['path'],
            'previousPath':文件.get('previousPath'),
        }),)

    def 格描述(自身,侧名:str,侧格:dict|None)->object:
        '分栏的一格。空侧没有行号'
        侧向='left' if 侧名=='L' else 'right'
        if 侧格 is None:
            return div({
                'data-dsh-css':样式模块,'class':'cell empty','data-diff-side':侧向,
            })
        行号=str(侧格['no'])
        附加={'data-old-line':行号} if 侧名=='L' else {'data-new-line':行号}
        return div(
            {'data-dsh-css':样式模块,'class':'cell '+侧格['kind'],'data-diff-side':侧向},
            行号格(行号),
            代码文字(侧格['text'],附加),
        )

    def 代码描述(自身,文件:dict)->object:
        '按统一或分栏把差异段排好。间隙按钮按段序号展开'
        #间隙成按钮，分栏成对，单栏一行三格
        段表=切出差异段(文件,自身.行表,自身.间隙)
        子节点=[]
        分栏=自身.属性.get('split')
        for 段 in 段表:
            if 段['kind']=='gap':
                数量=段.get('count')
                间隙文='其余未变更的行' if 数量 is None else str(数量)+' 行未变更'
                序号=段['index']

                def 点击_这段(事件:object|None=None,钉序号:int=序号):
                    '展开这一段'
                    自身.点击_间隙(钉序号)

                子节点.append(button({
                    'data-dsh-css':样式模块,'class':'gap','type':'button',
                    '被点击时':点击_这段,
                },间隙文))
                continue
            if 分栏:
                for 左右对 in 配对分栏行(段['rows']):
                    子节点.append(div(
                        {'data-dsh-css':样式模块,'class':'pair'},
                        自身.格描述('L',左右对['left']),
                        自身.格描述('R',左右对['right']),
                    ))
            else:
                for 差异行 in 段['rows']:
                    附加={}
                    if 差异行['old'] is not None:
                        附加['data-old-line']=str(差异行['old'])
                    if 差异行['new'] is not None:
                        附加['data-new-line']=str(差异行['new'])
                    子节点.append(div(
                        {'data-dsh-css':样式模块,'class':'line '+差异行['kind']},
                        行号格('' if 差异行['old'] is None else str(差异行['old'])),
                        行号格('' if 差异行['new'] is None else str(差异行['new'])),
                        代码文字(差异行['text'],附加),
                    ))

        #整块接收划选，分栏和换行只改属性
        块属性={
            'data-dsh-css':样式模块,'class':'code','tabindex':'0',
            '指针按下时':自身.按下,'指针松开时':自身.松开,
        }
        if 分栏:
            块属性['data-split']=''
        if 自身.属性.get('wrap'):
            块属性['data-wrap']=''
        return div(块属性,*子节点)

    def 体描述(自身,文件:dict)->list:
        '收起、说明、大文件或代码，按文件状态各给一段'
        if not 自身.展开:
            return []
        if 文件.get('binary'):
            return [p({'data-dsh-css':样式模块,'class':'fileNote'},'二进制文件，无法显示变更')]
        if 文件.get('oversized'):
            return [p({'data-dsh-css':样式模块,'class':'fileNote'},'文件太大，无法显示变更')]
        行数=统计画出的行数(文件)
        if 行数>大文件行数 and not 自身.强制:
            return [button({
                'data-dsh-css':样式模块,'class':'gap','type':'button',
                '被点击时':自身.点击_强制按钮,
            },'文件较大，'+str(行数)+' 行变更已收起')]
        return [自身.代码描述(文件)]

    def 渲染(自身)->object:
        '文件头在前，差异体按展开态接上'
        文件=自身.取文件()
        表={
            'data-dsh-css':样式模块,'class':'file',
            'id':'forge-file-'+文件['path'].replace('/','-'),
        }
        if 自身.展开:
            表['data-expanded']=''
        头子=[button({
            'data-dsh-css':样式模块,'class':'fileToggle','type':'button',
            '被点击时':自身.点击_文件头,
        })]
        坑=自身.取坑('标签')
        if 坑 is not None:
            头子.append(坑)
        for 文 in 徽标文(文件):
            头子.append(span({'data-dsh-css':样式模块,'class':'badge'},文))
        if callable(自身.属性.get('copyPath')):
            头子.append(button({
                'data-dsh-css':样式模块,'class':'tool','type':'button',
                '被点击时':自身.点击_复制按钮,
            },'复制路径'))
        子=[div({'data-dsh-css':样式模块,'class':'fileHeader'},*头子)]
        子.extend(自身.体描述(文件))
        return section(表,*子)
