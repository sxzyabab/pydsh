'一个版本的详细介绍。相对图片从 Host 上该文档旁边加载'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,p,section,span
lazy from ...ui_基础界面组件 import Markdown文本
lazy from ...ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式表
lazy from ...ui_基础界面组件 import 状态点标记
lazy from ...ui_基础界面组件 import 组件
lazy from ..样式_插件详情区 import 样式模块,所有样式 as 详情区样式表
lazy from .市场存储 import (
    详情键,详情变了,详情展示过大,详情展示网络,详情展示拒绝,详情展示无git,详情展示无效,
)

__all__=['插件详情区','详情文档状态','样式模块','所有样式']
所有样式=(*详情区样式表,*按钮样式表)


def 详情文档状态(读取:object)->dict:
    '加载中、找到文档、没有文档，或失败'
    if isinstance(读取,dict) and 读取.get('status')=='ready':
        if 读取.get('markdown') is None:
            return {'status':'none'}
        return {'status':'found','markdown':读取['markdown']}
    if isinstance(读取,dict) and 读取.get('status')=='error':
        return 读取
    return {'status':'loading'}


class 插件详情区(组件):
    '读当前版本的详细介绍。没有文档时不留内容'
    __样式表__=所有样式
    __监听事件__=(详情变了,)

    def __init__(自身,属性:object=None,**关键字参数:object):
        '只存请求与已经发起的那一读取'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已请求=None

    def 读详情(自身)->tuple:
        '这一轮读取结果、详情与正文标识'
        属性=自身.属性
        请求=属性.get('request') or {}
        键=详情键(请求)
        表=属性['详情存储'].读快照()
        状态=表.get(键) if isinstance(表,dict) else None
        if 状态 is None and 自身.已请求!=键 and 属性.get('loadDetail') is not None:
            自身.已请求=键
            属性['loadDetail'](请求)
        详情=None
        if isinstance(状态,dict) and 状态.get('status')=='ready':
            详情=状态.get('detail')
        文档标识=None
        原文=None
        if isinstance(详情,dict) and 详情.get('status')=='found':
            文档标识=详情.get('document')
            原文=详情.get('markdown')
        return 请求,键,状态,详情,文档标识,原文

    def 渲染(自身)->object:
        '按当前读取结果铺一块。失败给出原因和重试'
        # 找到放正文，没有就空，失败给重试，其余是骨架
        属性=自身.属性
        请求,键,状态,详情,文档标识,原文=自身.读详情()
        展示=自身.算展示(状态,详情,原文)
        壳属性={'class':'section','data-dsh-css':样式模块,'data-detail-document':''}
        if 展示.get('status')=='found':
            return section(壳属性,div({
                'class':'document','data-dsh-css':样式模块,'role':'region',
                'aria-label':'详细介绍','tabIndex':0,
            },自身.取坑(自身.正文标识(文档标识))))
        if 展示.get('status')=='none':
            return section(壳属性)
        if 展示.get('status')=='error':
            return section(壳属性,div({'class':'failure','data-dsh-css':样式模块},
                p({'class':'error','data-dsh-css':样式模块,'role':'alert'},
                    状态点标记(状态='error'),
                    展示.get('message') or '',
                ),
                按钮(子节点='重试',变体='outline',尺寸='sm',按下=自身.绑重试(属性,请求)),
            ))
        return section(壳属性,div({
            'class':'skeleton',
            'data-dsh-css':样式模块,
            'role':'status',
            'aria-label':'正在读取详细介绍',
            'aria-busy':'true',
        },
            span({'class':'bar long','data-dsh-css':样式模块}),
            span({'class':'bar long','data-dsh-css':样式模块}),
            span({'class':'bar short','data-dsh-css':样式模块}),
        ))

    def 算展示(自身,状态:object,详情:object,原文:object)->dict:
        '读取结果收成 loading、none、found 或 error'
        if isinstance(状态,dict) and 状态.get('status')=='error':
            原因=状态.get('failure')
            if isinstance(原因,详情展示过大):
                句='详细介绍或它所在的仓库超过大小限制，未加载'
            elif isinstance(原因,详情展示网络):
                句='无法连接到详细介绍的来源'
            elif isinstance(原因,详情展示拒绝):
                句='无法访问详细介绍所在的仓库，请检查 Git 凭据'
            elif isinstance(原因,详情展示无git):
                句='详细介绍所在的仓库需要用 Git 读取，但无法运行 Git。请安装 Git 后重试'
            elif isinstance(原因,详情展示无效):
                句='插件声明的详细介绍文件无效'
            else:
                句='无法读取详细介绍'
            return {'status':'error','message':句}
        if 状态 is None or (isinstance(状态,dict) and 状态.get('status')=='loading'):
            return {'status':'loading'}
        输入={'status':'ready','markdown':原文} if isinstance(详情,dict) else 状态
        return 详情文档状态(输入)

    def 正文标识(自身,文档标识:object)->str:
        '正文实例的标识。换文档就换一份实例，Markdown 重新解析'
        请求=自身.属性.get('request') or {}
        return '正文|'+str(文档标识)+'|'+str(请求.get('version'))

    def 子组件(自身)->tuple:
        '找到文档时一个 Markdown 正文。图片地址在这一轮先改成 Host 路由'
        属性=自身.属性
        请求,键,状态,详情,文档标识,原文=自身.读详情()
        if not isinstance(详情,dict) or 详情.get('status')!='found':
            return ()
        画出文=自身.改图片(原文 or '',文档标识,属性.get('detailImage'))
        return ((自身.正文标识(文档标识),Markdown文本,{'text':画出文}),)

    def 绑重试(自身,属性:dict,请求:dict)->可调用:
        '再读这一份文档'
        def 重试(事件:object=None):
            if 属性.get('retryDetail') is not None:
                属性['retryDetail'](请求)
        return 重试

    def 改图片(自身,原文:str,文档标识:object,解析:可调用|None)->str:
        '相对图片在源码里换成 Host 地址。非 http 不会被画成 img，链接目的地不动'
        if 解析 is None or 文档标识 is None or 原文=='':
            return 原文
        围栏=[]
        定义={}
        行起=0
        长度=len(原文)
        开着=None
        while True:
            行末=原文.find('\n',行起)
            if 行末<0:
                行末=长度
            行=原文[行起:行末]
            缩进=0
            while 缩进<len(行) and 缩进<3 and 行[缩进]==' ':
                缩进=缩进+1
            体=行[缩进:]
            if 开着 is not None:
                符,数,起=开着
                尾=len(体)
                while 尾>0 and 体[尾-1]==' ':
                    尾=尾-1
                核=体[:尾]
                全是=len(核)>=数
                下标=0
                while 全是 and 下标<len(核):
                    if 核[下标]!=符:
                        全是=False
                    下标=下标+1
                if 全是:
                    止=长度 if 行末==长度 else 行末+1
                    围栏.append((起,止))
                    开着=None
            elif (体.startswith('```') or 体.startswith('~~~')) and len(体)>=3:
                符=体[0]
                数=0
                while 数<len(体) and 体[数]==符:
                    数=数+1
                if 数>=3:
                    开着=(符,数,行起)
            elif len(体)>2 and 体[0]=='[':
                右=体.find(']')
                if 右>0 and 右+1<len(体) and 体[右+1]==':':
                    标=体[1:右]
                    余=体[右+2:].lstrip(' \t')
                    if 余.startswith('<') and '>' in 余:
                        定义[标.upper()]=余[1:余.find('>')]
                    elif 余!='':
                        定义[标.upper()]=余.split()[0]
            if 行末==长度:
                break
            行起=行末+1
        if 开着 is not None:
            围栏.append((开着[2],长度))
        出=[]
        游标=0
        区号=0
        while 游标<长度:
            while 区号<len(围栏) and 游标>=围栏[区号][1]:
                区号=区号+1
            if 区号<len(围栏) and 游标>=围栏[区号][0]:
                出.append(原文[游标:围栏[区号][1]])
                游标=围栏[区号][1]
                continue
            if 原文[游标]=='`':
                数=1
                while 游标+数<长度 and 原文[游标+数]=='`':
                    数=数+1
                关=原文.find('`'*数,游标+数)
                if 关<0:
                    出.append(原文[游标:])
                    break
                止=关+数
                出.append(原文[游标:止])
                游标=止
                continue
            if 游标+1>=长度 or 原文[游标]!='!' or 原文[游标+1]!='[':
                出.append(原文[游标])
                游标=游标+1
                continue
            右标=游标+2
            while 右标<长度:
                if 原文[右标]=='\\' and 右标+1<长度:
                    右标=右标+2
                    continue
                if 原文[右标]==']' or 原文[右标]=='\n':
                    break
                右标=右标+1
            if 右标>=长度 or 原文[右标]!=']':
                出.append(原文[游标])
                游标=游标+1
                continue
            替=原文[游标+2:右标]
            后=右标+1
            种类=None
            目的=None
            目的起=None
            目的止=None
            收尾=None
            if 后<长度 and 原文[后]=='(':
                目的起=后+1
                if 目的起<长度 and 原文[目的起]=='<':
                    尾=原文.find('>',目的起+1)
                    if 尾<0:
                        出.append(原文[游标])
                        游标=游标+1
                        continue
                    目的=原文[目的起+1:尾]
                    目的止=尾+1
                else:
                    指针=目的起
                    深=0
                    while 指针<长度:
                        if 原文[指针]=='\\' and 指针+1<长度:
                            指针=指针+2
                            continue
                        if 原文[指针]=='(':
                            深=深+1
                            指针=指针+1
                            continue
                        if 原文[指针]==')' and 深==0:
                            break
                        if 原文[指针]==')':
                            深=深-1
                            指针=指针+1
                            continue
                        if 原文[指针] in ' \t\r\n' and 深==0:
                            break
                        指针=指针+1
                    目的=原文[目的起:指针]
                    目的止=指针
                指针=目的止
                while 指针<长度 and 原文[指针] in ' \t\r\n':
                    指针=指针+1
                if 指针<长度 and 原文[指针] in '"\'':
                    引=原文[指针]
                    指针=指针+1
                    while 指针<长度 and 原文[指针]!=引:
                        if 原文[指针]=='\\' and 指针+1<长度:
                            指针=指针+2
                        else:
                            指针=指针+1
                    if 指针<长度 and 原文[指针]==引:
                        指针=指针+1
                elif 指针<长度 and 原文[指针]=='(':
                    指针=指针+1
                    while 指针<长度 and 原文[指针]!=')':
                        指针=指针+1
                    if 指针<长度:
                        指针=指针+1
                while 指针<长度 and 原文[指针] in ' \t':
                    指针=指针+1
                if 指针>=长度 or 原文[指针]!=')':
                    出.append(原文[游标])
                    游标=游标+1
                    continue
                收尾=指针+1
                种类='内联'
            elif 后<长度 and 原文[后]=='[':
                尾=原文.find(']',后+1)
                if 尾<0:
                    出.append(原文[游标])
                    游标=游标+1
                    continue
                标=原文[后+1:尾]
                if 标=='':
                    标=替
                目的=定义.get(标.upper())
                收尾=尾+1
                种类='引用'
            else:
                目的=定义.get(替.upper())
                if 目的 is None:
                    出.append(原文[游标])
                    游标=游标+1
                    continue
                收尾=后
                种类='短'
            if 目的 is None or 目的=='':
                出.append(原文[游标:收尾])
                游标=收尾
                continue
            新=解析(文档标识,目的)
            if isinstance(新,str) is not True or 新=='':
                出.append(原文[游标:收尾])
                游标=收尾
                continue
            if ' ' in 新 or '(' in 新 or ')' in 新:
                新='<'+新+'>'
            if 种类=='内联':
                出.append(原文[游标:目的起])
                出.append(新)
                出.append(原文[目的止:收尾])
            else:
                出.append('![')
                出.append(替)
                出.append('](')
                出.append(新)
                出.append(')')
            游标=收尾
        return ''.join(出)
