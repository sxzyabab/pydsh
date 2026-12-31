'''图标库：SVG 子标签、描边画稿、描边图标与全部具名图标。SVG 子标签直接取桥接层的矢量元素'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import 元素 as 元素基类
lazy from pywebbridge.元素.SVG import (
    animate,
    circle,
    clipPath,
    defs,
    foreignObject,
    g,
    line,
    linearGradient,
    mask,
    path,
    rect,
    stop,
    svg,
)
lazy from ..异常 import 基础界面错误#图标名写错要当场报错，不画空图标
lazy from .图标表 import 图标表
if 仅类型检查:
    from pywebbridge.元素 import 元素

__all__=[#仅中文公开名
    #SVG 子标签
    'svg','g','path','rect','circle','line','defs','clipPath',
    'linearGradient','stop','foreignObject','animate','webview',
    #描边
    '描边图标工具','描边画稿集','描边图标集',
    '常规描边','中等描边',
    #图标查找
    '图标属性','图标','图标表',
    #具名图标
    '具名图标',
]

常规描边=1
中等描边=1.3#比常规粗，用来强调


class webview(元素基类):
    'Electron 的嵌入网页视图。是 HTML 自定义元素，不能进 SVG 命名空间'
    元素标识='webview'


class 描边图标工具:
    '描边与填充图标的共用画法，以及图标属性的读取'

    @staticmethod
    def 画描边(属性:object,视图框:str,路径列表:list,默认尺寸:int,描边宽:int|float)->元素:
        '画出 currentColor 描边 svg。路径项是 d 字符串，或带 fill 的字典'
        合成=属性 if isinstance(属性,dict) else {}
        尺寸=合成.get('size')
        尺寸=默认尺寸 if 尺寸 is None else 尺寸
        图属性={
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':视图框,
            'fill':'none',
            'xmlns':'http://www.w3.org/2000/svg',
            'aria-hidden':'true',
            'stroke-width':str(描边宽),
        }
        类名=合成.get('class')
        if isinstance(类名,str) and 类名!='':
            图属性['class']=类名
        #字符串路径描 currentColor，字典照抄 fill、stroke 与线帽
        路列=[]
        for 项 in 路径列表:
            if isinstance(项,str):
                路列.append(path({'d':项,'stroke':'currentColor'}))
            else:
                路属性={'d':项['d']}
                if 'fill' in 项:
                    路属性['fill']=项['fill']
                if 'stroke' in 项:
                    路属性['stroke']=项['stroke']
                if 'strokeLinecap' in 项:
                    路属性['stroke-linecap']=项['strokeLinecap']
                if 'strokeLinejoin' in 项:
                    路属性['stroke-linejoin']=项['strokeLinejoin']
                路列.append(path(路属性))
        return svg(图属性,*路列)

    @staticmethod
    def 描边图标(属性:object,视图框:str,路径列表:list,默认尺寸:int=16,描边宽:int|float=1)->元素:
        '画出 currentColor 描边或填充图标。描边宽度写在 svg 上'
        合成=属性 if isinstance(属性,dict) else {}
        尺寸=合成.get('size')
        尺寸=默认尺寸 if 尺寸 is None else 尺寸
        图属性={
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':视图框,
            'fill':'none',
            'xmlns':'http://www.w3.org/2000/svg',
            'aria-hidden':'true',
            'stroke-width':str(描边宽),
        }
        类名=合成.get('class')
        if isinstance(类名,str) and 类名!='':
            图属性['class']=类名
        样式模块=合成.get('data-dsh-css')
        if isinstance(样式模块,str) and 样式模块!='':
            图属性['data-dsh-css']=样式模块#图标直接挂在描述树里时也要能命中模块样式
        #字符串走描边；rect 与字典路径按项上的 fill、stroke 写
        子=[]
        for 项 in 路径列表:
            if isinstance(项,str):
                子.append(path({'d':项,'stroke':'currentColor'}))
            elif 项.get('tag')=='rect':
                矩属性={}
                for 键 in ('x','y','width','height','rx'):
                    if 键 in 项:
                        矩属性[键]=str(项[键])
                if 'stroke' in 项:
                    矩属性['stroke']=项['stroke']
                if 'fill' in 项:
                    矩属性['fill']=项['fill']
                子.append(rect(矩属性))
            else:
                路属性={'d':项['d']}
                if 'fill' in 项:
                    路属性['fill']=项['fill']
                if 'stroke' in 项:
                    路属性['stroke']=项['stroke']
                if 'strokeWidth' in 项:
                    路属性['stroke-width']=str(项['strokeWidth'])
                if 'strokeLinecap' in 项:
                    路属性['stroke-linecap']=项['strokeLinecap']
                if 'strokeLinejoin' in 项:
                    路属性['stroke-linejoin']=项['strokeLinejoin']
                子.append(path(路属性))
        return svg(图属性,*子)

    @staticmethod
    def 取尺寸(属性:object,默认:object)->object:
        '缺省用字形自身绘制尺寸，宽高同一值'
        if 属性 is None:
            return 默认
        if isinstance(属性,dict):
            尺寸=属性.get('size')
            return 默认 if 尺寸 is None else 尺寸
        值=getattr(属性,'size',None)
        return 默认 if 值 is None else 值

    @staticmethod
    def 取类名(属性:object)->object|None:
        '颜色走 currentColor，这里只取布局类名'
        if 属性 is None:
            return None
        if isinstance(属性,dict):
            return 属性.get('class')
        return getattr(属性,'className',None)

    @staticmethod
    def 规范化路径(项:str|dict)->dict:
        '字符串变仅 d；字典原样透传（transform/stroke/opacity/mask/fillRule）'
        if isinstance(项,str):
            return {'d':项}
        return 项


class 描边画稿集:
    '气泡、地球、代码括号、文档与文件夹这几份描边画稿'
    @staticmethod
    def 新聊(属性:object,描边宽:int|float)->元素:
        '气泡里一个加号'
        合成=dict(属性 if isinstance(属性,dict) else {})
        return 描边图标工具.画描边(合成,'0 0 16 16',[
            'M2.37091 11.2501C1.58745 9.89288 1.32067 8.29835 1.61969 6.76006C1.91872 5.22177 2.76342 3.8433 3.99826 2.87846C5.2331 1.91362 6.77494 1.42737 8.33988 1.50925C9.90482 1.59113 11.3875 2.23562 12.5149 3.32406C13.6425 4.41269 14.3387 5.87206 14.4754 7.4334C14.612 8.99474 14.18 10.5529 13.2587 11.8209C12.3375 13.0888 10.9891 13.9813 9.46194 14.3337C8.18691 14.628 6.85895 14.5294 5.64989 14.0605C5.1712 13.8748 4.76962 13.4932 4.26534 13.3967C3.67413 13.2835 2.95257 13.5598 2.03794 14.3337',
            'M8 5V11',
            'M5 8H11',
        ],16,描边宽)

    @staticmethod
    def 聊天线(属性:object,描边宽:int|float)->元素:
        '气泡里两行字'
        return 描边图标工具.画描边(属性 if isinstance(属性,dict) else {},'0 0 16 16',[
            'M5 6.75H11',
            'M5 9H8',
            'M2.37067 11.2497C1.5872 9.89252 1.32042 8.29798 1.61945 6.7597C1.91847 5.22141 2.76317 3.84293 3.99801 2.87809C5.23285 1.91325 6.7747 1.427 8.33964 1.50888C9.90458 1.59076 11.3873 2.23526 12.5147 3.32369C13.6422 4.41232 14.3384 5.8717 14.4751 7.43304C14.6118 8.99438 14.1797 10.5525 13.2585 11.8205C12.3372 13.0885 10.9889 13.9809 9.4617 14.3334C8.18666 14.6277 6.8587 14.529 5.64964 14.0601C5.17095 13.8745 4.76937 13.4929 4.26509 13.3963C3.67389 13.2832 2.95232 13.5595 2.0377 14.3334',
        ],16,描边宽)

    @staticmethod
    def 地球(属性:object,描边宽:int|float)->元素:
        '地球轮廓'
        return 描边图标工具.画描边(属性 if isinstance(属性,dict) else {},'0 0 16 16',[
            'M7.99986 14.0887C11.3626 14.0887 14.0886 11.3627 14.0886 7.99998C14.0886 4.63727 11.3626 1.91125 7.99986 1.91125C4.63715 1.91125 1.91113 4.63727 1.91113 7.99998C1.91113 11.3627 4.63715 14.0887 7.99986 14.0887Z',
            {'d':'M2.34619 8H13.6538','stroke':'currentColor','strokeLinecap':'square'},
            'M7.99976 14.0889C9.23509 14.0889 10.1743 11.3629 10.1743 8.00006C10.1743 4.63739 9.23509 1.91138 7.99976 1.91138',
            'M7.99973 14.0889C6.76445 14.0889 5.8252 11.3629 5.8252 8.00006C5.8252 4.63739 6.76445 1.91138 7.99973 1.91138',
        ],14,描边宽)

    @staticmethod
    def 代码括号(属性:object,描边宽:int|float)->元素:
        '代码括号'
        return 描边图标工具.画描边(属性 if isinstance(属性,dict) else {},'0 0 16 16',[
            'M4.67398 4.25061L1.36094 7.86484C1.29085 7.9413 1.29085 8.05866 1.36094 8.13513L4.67398 11.7494',
            'M11.3262 4.25061L14.6392 7.86484C14.7093 7.9413 14.7093 8.05866 14.6392 8.13513L11.3262 11.7494',
            'M9.56222 3.62573L6.43774 12.3743',
        ],14,描边宽)

    @staticmethod
    def 浏览(属性:object,描边宽:int|float)->元素:
        '文档浏览'
        return 描边图标工具.画描边(属性 if isinstance(属性,dict) else {},'0 0 16 16',[
            'M4.9375 5.90295H11.0625',
            'M4.9375 9.02991H8.27841',
            {'d':'M12.5 1.32617C13.3039 1.32617 14 1.95171 14 2.77637V13.2246C13.9996 14.0489 13.3036 14.6738 12.5 14.6738H3.5C2.69637 14.6738 2.00042 14.0489 2 13.2246V2.77637C2 1.95171 2.69613 1.32617 3.5 1.32617H12.5ZM3.5 2.32617C3.1993 2.32617 3 2.55186 3 2.77637V13.2246C3.00044 13.4489 3.19963 13.6738 3.5 13.6738H12.5C12.8004 13.6738 12.9996 13.4489 13 13.2246V2.77637C13 2.55186 12.8007 2.32617 12.5 2.32617H3.5Z','fill':'currentColor'},
        ],16,描边宽)

    @staticmethod
    def 关文件夹(属性:object,描边宽:int|float)->元素:
        '合上的文件夹'
        return 描边图标工具.画描边(属性 if isinstance(属性,dict) else {},'0 0 16 16',[
            'M1.50439 3.11059C1.50439 2.55831 1.95211 2.1106 2.50439 2.1106H5.43389C5.67773 2.1106 5.91318 2.19969 6.09593 2.36113L7.71649 3.79265C7.89924 3.95409 8.1347 4.04319 8.3785 4.04319H13.4958C14.0481 4.04319 14.4958 4.4909 14.4958 5.04319V12.8894C14.4958 13.4417 14.0481 13.8894 13.4958 13.8894H2.50439C1.95211 13.8894 1.50439 13.4417 1.50439 12.8894V4.04319V3.11059Z',
            'M3.63501 7.66614H12.3647',
        ],16,描边宽)


class 描边图标集:
    '一组逐条描出几何的具名图标。默认尺寸与描边宽随条目定'
    @staticmethod
    def 下箭头(属性:dict|None=None,描边宽:int|float=1)->元素:
        '一条 V 形折角，尖端朝下'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            'M4 6L7.29289 9.29289C7.68342 9.68342 8.31658 9.68342 8.70711 9.29289L12 6',
        ],14,描边宽)

    @staticmethod
    def 下箭头中等(属性:dict|None=None)->元素:
        '一条中粗描边的 V 形折角，尖端朝下'
        return 描边图标集.下箭头(属性,中等描边)

    @staticmethod
    def 停止填充(属性:dict|None=None,描边宽:int|float=1)->元素:
        '实心圆角方块，边长不随描边变粗'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            {'d':'M12.5 2.5H3.5C2.94772 2.5 2.5 2.94772 2.5 3.5V12.5C2.5 13.0523 2.94772 13.5 3.5 13.5H12.5C13.0523 13.5 13.5 13.0523 13.5 12.5V3.5C13.5 2.94772 13.0523 2.5 12.5 2.5Z','fill':'currentColor'},
        ],16,描边宽)

    @staticmethod
    def 停止填充中等(属性:dict|None=None)->元素:
        '实心圆角方块，几何与常规版相同'
        return 描边图标集.停止填充(属性,中等描边)

    @staticmethod
    def 勾圈(属性:dict|None=None,描边宽:int|float=1)->元素:
        '圆环内一个实心对勾'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            {'d':'M12.5303 6.53027L8.80273 10.2578C8.54967 10.5109 8.31796 10.7439 8.10645 10.9141C7.88375 11.0932 7.616 11.2602 7.27344 11.3145C7.09229 11.3431 6.90771 11.3431 6.72656 11.3145C6.384 11.2602 6.11625 11.0932 5.89355 10.9141C5.68204 10.7439 5.45033 10.5109 5.19727 10.2578L3.46973 8.53027L4.53027 7.46973L6.25781 9.19727C6.53457 9.47402 6.70036 9.63859 6.83398 9.74609C6.95637 9.84453 6.98241 9.83644 6.96094 9.83301C6.98679 9.83709 7.01321 9.83709 7.03906 9.83301C7.01759 9.83644 7.04363 9.84453 7.16602 9.74609C7.29964 9.63859 7.46543 9.47402 7.74219 9.19727L11.4697 5.46973L12.5303 6.53027Z','fill':'currentColor'},
            {'d':'M14.5996 8C14.5996 4.35492 11.6451 1.40039 8 1.40039C4.35492 1.40039 1.40039 4.35492 1.40039 8C1.40039 11.6451 4.35492 14.5996 8 14.5996C11.6451 14.5996 14.5996 11.6451 14.5996 8ZM15.9004 8C15.9004 12.363 12.363 15.9004 8 15.9004C3.63695 15.9004 0.0996094 12.363 0.0996094 8C0.0996094 3.63695 3.63695 0.0996094 8 0.0996094C12.363 0.0996094 15.9004 3.63695 15.9004 8Z','fill':'currentColor'},
        ],16,描边宽)

    @staticmethod
    def 勾圈中等(属性:dict|None=None)->元素:
        '圆环内一个实心对勾，中粗描边'
        return 描边图标集.勾圈(属性,中等描边)

    @staticmethod
    def 关闭描边(属性:dict|None=None)->元素:
        '交叉的两条细斜线'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            'M2.5 2.5L13.5 13.5',
            'M13.5 2.5L2.5 13.5',
        ],16,常规描边)

    @staticmethod
    def 加载描边(属性:dict|None=None)->元素:
        '缺口圆环，细描边'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            'M12.596 12.596C11.687 13.5049 10.5288 14.1239 9.26798 14.3747C8.00716 14.6255 6.70028 14.4968 5.51261 14.0048C4.32494 13.5129 3.30981 12.6798 2.59557 11.611C1.88134 10.5421 1.50008 9.2855 1.5 7.99998C1.50008 6.71446 1.88134 5.45783 2.59557 4.38898C3.30981 3.32013 4.32494 2.48707 5.51261 1.99513C6.70028 1.50319 8.00716 1.37447 9.26798 1.62524C10.5288 1.87602 11.687 2.49502 12.596 3.40398',
        ],16,常规描边)

    @staticmethod
    def 勾描边(属性:dict|None=None)->元素:
        '一条细描边的对勾'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            'M2.25 8.5L5.49732 11.7473C5.90519 12.1552 6.57263 12.1344 6.95426 11.7018L13.75 4',
        ],16,常规描边)

    @staticmethod
    def 复制描边(属性:dict|None=None)->元素:
        '一个描边方框后面压着第二个框的顶边'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            {'tag':'rect','x':'1.52075','y':'4.07373','width':'10.3932','height':'10.3932','rx':'2','stroke':'currentColor'},
            {'d':'M11.9792 1.53296C13.36 1.53296 14.4792 2.65225 14.4792 4.03296V9.42847C14.4792 10.3756 13.9521 11.1987 13.1755 11.6228V10.3298C13.3652 10.0787 13.4792 9.7674 13.4792 9.42847V4.03296C13.4792 3.20453 12.8077 2.53296 11.9792 2.53296H6.58374C6.27966 2.53301 5.99684 2.6235 5.7605 2.77905H4.42358C4.85652 2.03463 5.66056 1.53304 6.58374 1.53296H11.9792Z','fill':'currentColor'},
        ],16,常规描边)

    @staticmethod
    def 不换行填充(属性:dict|None=None)->元素:
        '左右两条竖边界，中间一条通到底的右箭头'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            {'d':'M2 15H1V1H2V15Z','fill':'currentColor'},
            {'d':'M12.3535 7.64645C12.5487 7.84171 12.5487 8.15829 12.3535 8.35355L9.85352 10.8535L9.14648 10.1465L10.793 8.5H3.5V7.5H10.793L9.14648 5.85352L9.85352 5.14648L12.3535 7.64645Z','fill':'currentColor'},
            {'d':'M15 15H14V1H15V15Z','fill':'currentColor'},
        ],16,常规描边)

    @staticmethod
    def 换行填充(属性:dict|None=None)->元素:
        '左右两条竖边界，中间一条折返的箭头'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            {'d':'M10.9999 8C10.9999 6.89543 10.1046 6 9 6H4.5V5H9C10.6568 5 11.9999 6.34315 11.9999 8C11.9999 9.65685 10.6568 11 9 11H6.20703L6.85351 11.6465L6.14648 12.3535L4.64652 10.8536C4.45126 10.6583 4.45126 10.3417 4.64652 10.1464L6.14648 8.64648L6.85351 9.35352L6.20703 10H9C10.1046 10 10.9999 9.10457 10.9999 8Z','fill':'currentColor'},
            {'d':'M2 15H1V1H2V15Z','fill':'currentColor'},
            {'d':'M15 15H14V1H15V15Z','fill':'currentColor'},
        ],16,常规描边)

    @staticmethod
    def 信息描边(属性:dict|None=None)->元素:
        '细线圆圈内一个小写 i：上点下竖'
        return 描边图标工具.描边图标(属性,'0 0 14 14',[
            {'d':'M12.5757 7.00012C12.5757 3.92085 10.0794 1.42463 7.00012 1.42456C3.9208 1.42456 1.42456 3.9208 1.42456 7.00012C1.42463 10.0794 3.92085 12.5757 7.00012 12.5757C10.0793 12.5756 12.5756 10.0793 12.5757 7.00012ZM13.8002 7.00012C13.8001 10.7559 10.7559 13.8001 7.00012 13.8002C3.2443 13.8002 0.199291 10.7559 0.199219 7.00012C0.199219 3.24426 3.24426 0.199219 7.00012 0.199219C10.7559 0.199291 13.8002 3.2443 13.8002 7.00012Z','fill':'currentColor'},
            {'d':'M7.6127 3.18921V4.55986H6.38735V3.18921H7.6127Z','fill':'currentColor'},
            {'d':'M7.6127 5.68921V10.8109H6.38735V5.68921H7.6127Z','fill':'currentColor'},
        ],14,常规描边)


class 图标(svg):
    '按名画 svg。名字不在图标表里就抛，不返回空图标。'
    def __init__(自身,图标名:str,属性:dict|None=None,默认尺寸:int|None=None):
        '名字、可选属性与缺省尺寸。属性可以是 dict，也可以是带 size/className 的对象'
        合成=dict(属性 or {})
        图标名=str(图标名)
        if 图标名 in 图标表:
            描=图标表[图标名]
        else:
            #图标名写在代码里，是契约键，不是用户数据，缺了就是程序写错
            raise 基础界面错误('图标表里没有这个图标：'+图标名)
        尺=默认尺寸 if 默认尺寸 is not None else 描.get('defaultSize',16)
        边=描边图标工具.取尺寸(合成,尺)
        宽因=描.get('widthFactor')
        宽=边*宽因 if 宽因 is not None else 边
        规则=描.get('fillRule')
        #描边画法的图标整图 fill=none，逐路径默认走 currentColor 描边
        描边宽=描.get('描边宽度')
        #图形先收进一个容器；有裁剪框时容器整体被裁
        图形=[]
        for 项 in 描['paths']:
            路=描边图标工具.规范化路径(项)
            填=路.get('fill')
            路属性={'d':路.get('d')}
            if 描边宽 is not None:
                路属性['fill']='none' if 填 is None else 填
                路属性['stroke']='currentColor' if 路.get('stroke') is None else 路['stroke']
            else:
                路属性['fill']='currentColor' if 填 is None else 填
            for 键,特性 in (('transform','transform'),('stroke','stroke'),
                    ('opacity','opacity'),('mask','mask'),
                    ('strokeLinecap','stroke-linecap'),('strokeLinejoin','stroke-linejoin')):
                值=路.get(键)
                if 值 is not None:
                    路属性[特性]=值
            if 路.get('strokeWidth') is not None:
                #丢掉会让线条变细；clip 与 mask 丢掉会溢出或把镂空涂实
                路属性['stroke-width']=str(路['strokeWidth'])
            规则值=路.get('fillRule',规则)
            if 规则值 is not None:
                路属性['fill-rule']=规则值
            图形.append(path(路属性))
        矩形表=描.get('rects')
        if isinstance(矩形表,list):
            for 矩 in 矩形表:
                填=矩.get('fill')
                矩属性={'fill':'currentColor' if 填 is None else 填}
                for 键 in ('x','y','width','height','rx','transform'):
                    值=矩.get(键)
                    if 值 is not None:
                        矩属性[键]=值
                图形.append(rect(矩属性))
        裁剪=描.get('clipPath')
        遮罩=描.get('mask')
        #defs 里先放引用目标，再用图形引用它们
        定义=[]
        if 遮罩 is not None:
            #遮罩里的矩形与圆用视框坐标，必须声明 userSpaceOnUse，
            #否则会被当成 0..1 的对象包围盒，整个图标都被裁没
            遮罩子=[]
            for 矩 in 遮罩.get('rects',[]):
                遮罩子.append(rect({键:str(值) for 键,值 in 矩.items()}))
            for 圆 in 遮罩.get('circles',[]):
                遮罩子.append(circle({键:str(值) for 键,值 in 圆.items()}))
            定义.append(mask({
                'id':遮罩['id'],
                'maskUnits':'userSpaceOnUse',
                'maskContentUnits':'userSpaceOnUse',
                'x':'0','y':'0',
                'width':str(遮罩.get('width',边)),
                'height':str(遮罩.get('height',边)),
            },*遮罩子))
        if 裁剪 is not None:
            定义.append(clipPath({'id':裁剪['id'],'clipPathUnits':'userSpaceOnUse'},
                rect({'x':'0','y':'0','width':str(裁剪['width']),
                    'height':str(裁剪['height'])})))
        子=[defs({},*定义)] if len(定义)>0 else []
        if 裁剪 is not None:
            子.append(g({'clip-path':f"url(#{裁剪['id']})"},*图形))
        else:
            子.extend(图形)
        类名=描边图标工具.取类名(合成)
        标记类='图标' if not (isinstance(类名,str) and 类名!='') else '图标 '+类名
        图属性={
            'xmlns':'http://www.w3.org/2000/svg',
            'viewBox':描['viewBox'],
            'width':str(宽),
            'height':str(边),
            #描边画法整图不填充，描边宽写在根上；填充画法反过来只给 currentColor
            'fill':'none' if 描边宽 is not None else 'currentColor',
            'aria-hidden':'true',
            'class':标记类,
        }
        if 描边宽 is not None:
            图属性['stroke-width']=str(描边宽)
        super().__init__(图属性,*子)


class 具名图标:
    '图标表里的具名入口。每个方法只交出对应那枚图标的描述'
    @staticmethod
    def 下chevron14(属性:dict|None=None)->元素:
        '向下的 V 形折角'
        return 图标('chevron-down-14',属性)

    @staticmethod
    def 勾16(属性:dict|None=None)->元素:
        '一个对勾'
        return 图标('check-16',属性)

    @staticmethod
    def 勾14(属性:dict|None=None)->元素:
        '一个对勾'
        return 图标('check-14',属性)

    @staticmethod
    def 复制16(属性:dict|None=None)->元素:
        '两个错开的圆角方框'
        return 图标('copy-16',属性)

    @staticmethod
    def 警告16(属性:dict|None=None)->元素:
        '圆圈内一个感叹号'
        return 图标('warning-16',属性)#14 视口

    @staticmethod
    def 地球14(属性:dict|None=None)->元素:
        '球面上交错的经纬弧线'
        return 图标('globe-14',属性)

    @staticmethod
    def 新聊16(属性:dict|None=None)->元素:
        '圆形对话气泡，正中一个加号'
        return 图标('new-chat-16',属性)

    @staticmethod
    def 检索16(属性:dict|None=None)->元素:
        '一个圆圈接一条斜柄'
        return 图标('search-16',属性)

    @staticmethod
    def 清单14(属性:dict|None=None)->元素:
        '两行条目，每行左侧圆圈右侧横线'
        return 图标('checklist-14',属性)

    @staticmethod
    def 浏览16(属性:dict|None=None)->元素:
        '方框内两条长短不一的横线'
        return 图标('browse-16',属性)

    @staticmethod
    def 编辑16(属性:dict|None=None)->元素:
        '斜放的笔，笔尖下方一条横线'
        return 图标('edit-16',属性)

    @staticmethod
    def 代码16(属性:dict|None=None)->元素:
        '两竖两横交叉成的井号'
        return 图标('code-16',属性)

    @staticmethod
    def 接口14(属性:dict|None=None)->元素:
        '圆角方框内一个尖角朝右的折角，右侧一条短横线'
        return 图标('api-14',属性)

    @staticmethod
    def 星闪16(属性:dict|None=None)->元素:
        '三颗大小不一的四角星'
        return 图标('sparkle-16',属性)

    @staticmethod
    def 检视12(属性:dict|None=None)->元素:
        '左右尖括号夹一条斜线'
        return 图标('inspect-12',属性,12)

    @staticmethod
    def 提问14(属性:dict|None=None)->元素:
        '圆圈内一个问号'
        return 图标('question-14',属性)

    @staticmethod
    def 设置14(属性:dict|None=None)->元素:
        '齿轮轮廓，中间一个圆孔'
        return 图标('settings-14',属性)

    @staticmethod
    def 设置16(属性:dict|None=None)->元素:
        '齿轮轮廓，中间一个圆孔'
        return 图标('settings-16',属性)

    @staticmethod
    def 左栏16(属性:dict|None=None)->元素:
        '圆角方框，左侧一道竖分隔线'
        return 图标('panel-left-16',属性)

    @staticmethod
    def 省略16(属性:dict|None=None)->元素:
        '横向三个圆点'
        return 图标('ellipsis-16',属性)

    @staticmethod
    def 加号16(属性:dict|None=None)->元素:
        '一个十字'
        return 图标('plus-16',属性)

    @staticmethod
    def 分支16(属性:dict|None=None)->元素:
        '右侧上下各一个圆点，左侧一条横线分叉连向两处'
        return 图标('branch-16',属性)

    @staticmethod
    def 左chevron14(属性:dict|None=None)->元素:
        '向左的 V 形折角'
        return 图标('chevron-left-14',属性)

    @staticmethod
    def 右chevron14(属性:dict|None=None)->元素:
        '向右的 V 形折角'
        return 图标('chevron-right-14',属性)

    @staticmethod
    def 右三角14(属性:dict|None=None)->元素:
        '实心右指小三角'
        return 图标('triangle-right-14',属性)

    @staticmethod
    def 上chevron14(属性:dict|None=None)->元素:
        '向上的 V 形折角'
        return 图标('chevron-up-14',属性)

    @staticmethod
    def 关闭16(属性:dict|None=None)->元素:
        '交叉的两条斜线'
        return 图标('close-16',属性)

    @staticmethod
    def 关闭填14(属性:dict|None=None)->元素:
        '粗壮的两条交叉斜杠'
        return 图标('close-fill-14',属性)

    @staticmethod
    def 刷新16(属性:dict|None=None)->元素:
        '几乎成圈的弧线，一端带箭头'
        return 图标('refresh-16',属性)

    @staticmethod
    def 刷新14(属性:dict|None=None)->元素:
        '几乎成圈的弧线，一端带箭头'
        return 图标('refresh-14',属性)

    @staticmethod
    def 赞16(属性:dict|None=None)->元素:
        '拇指朝上的手，旁边一条竖条'
        return 图标('like-16',属性)

    @staticmethod
    def 赞填16(属性:dict|None=None)->元素:
        '拇指朝上的实心手，旁边一条实心竖条'
        return 图标('like-fill-16',属性)

    @staticmethod
    def 踩16(属性:dict|None=None)->元素:
        '拇指朝下的手，旁边一条竖条'
        return 图标('dislike-16',属性)

    @staticmethod
    def 踩填16(属性:dict|None=None)->元素:
        '拇指朝下的实心手，旁边一条实心竖条'
        return 图标('dislike-fill-16',属性)

    @staticmethod
    def 分享16(属性:dict|None=None)->元素:
        '带尾巴的向右箭头'
        return 图标('share-16',属性)

    @staticmethod
    def 思考14(属性:dict|None=None)->元素:
        '四瓣圆环，中心一个圆点'
        return 图标('think-14',属性)

    @staticmethod
    def 思考16(属性:dict|None=None)->元素:
        '四瓣圆环，中心一个圆点'
        return 图标('think-16',属性)

    @staticmethod
    def 智能体预设16(属性:dict|None=None)->元素:
        '一大两小三个圆点，用弧线连成三角'
        return 图标('agent-preset-16',属性)

    @staticmethod
    def 链接14(属性:dict|None=None)->元素:
        '两个扣在一起的链环'
        return 图标('link-14',属性)

    @staticmethod
    def 链接16(属性:dict|None=None)->元素:
        '两个扣在一起的链环'
        return 图标('link-16',属性)

    @staticmethod
    def 右上14(属性:dict|None=None)->元素:
        '指向右上的斜箭头'
        return 图标('right-up-14',属性)#8 默认

    @staticmethod
    def 右上16(属性:dict|None=None)->元素:
        '指向右上的斜箭头'
        return 图标('right-up-16',属性)

    @staticmethod
    def 增强16(属性:dict|None=None)->元素:
        '三条等宽横线，最下方还有一条更短的横线'
        return 图标('enhance-16',属性)

    @staticmethod
    def 垃圾桶16(属性:dict|None=None)->元素:
        '桶盖加桶身，桶身内有两条竖纹'
        return 图标('trash-16',属性)

    @staticmethod
    def 用户16(属性:dict|None=None)->元素:
        '上方一个圆头，下方一段肩弧'
        return 图标('user-16',属性)

    @staticmethod
    def 发送16(属性:dict|None=None)->元素:
        '竖直向上的箭头'
        return 图标('send-16',属性)

    @staticmethod
    def 发送14(属性:dict|None=None)->元素:
        '竖直向上的箭头'
        return 图标('send-14',属性)

    @staticmethod
    def 停止16(属性:dict|None=None)->元素:
        '实心圆角方块'
        return 图标('stop-16',属性)

    @staticmethod
    def 回形针16(属性:dict|None=None)->元素:
        '弯折两圈的回形针'
        return 图标('paperclip-16',属性)

    @staticmethod
    def 加载16(属性:dict|None=None)->元素:
        '缺口圆环'
        return 图标('loading-16',属性)

    @staticmethod
    def 下载16(属性:dict|None=None)->元素:
        '向下箭头落在一条托盘横线上'
        return 图标('download-16',属性)

    @staticmethod
    def 播放16(属性:dict|None=None)->元素:
        '圆环内一个实心三角'
        return 图标('play-16',属性)

    @staticmethod
    def 暂停16(属性:dict|None=None)->元素:
        '圆环内两条竖条'
        return 图标('pause-16',属性)

    @staticmethod
    def 全屏16(属性:dict|None=None)->元素:
        '两条对角折角箭头朝外张开'
        return 图标('fullscreen-16',属性)

    @staticmethod
    def Cordis插件14(属性:dict|None=None)->元素:
        '四个内凹尖角围成的方块，中央一个小方孔'
        return 图标('cordis-plugin-14',属性)

    @staticmethod
    def 个性化16(属性:dict|None=None)->元素:
        '三条横轴上各嵌一个可滑动圆钮'
        return 图标('personalization-16',属性)

    @staticmethod
    def 项目加16(属性:dict|None=None)->元素:
        '文件夹轮廓，右上角一个加号'
        return 图标('project-add-16',属性)

    @staticmethod
    def 开文件夹线16(属性:dict|None=None)->元素:
        '敞口文件夹的轮廓线'
        return 图标('folder-open-outline-16',属性)

    @staticmethod
    def 开文件夹16(属性:dict|None=None)->元素:
        '敞口文件夹，前面板淡色填充'
        return 图标('folder-open-16',属性)

    @staticmethod
    def 关文件夹16(属性:dict|None=None)->元素:
        '闭合文件夹的轮廓线'
        return 图标('folder-close-16',属性)

    @staticmethod
    def 树拐角8x10(属性:dict|None=None)->元素:
        '一条竖线到底部接一条横线的直角'
        return 图标('tree-corner-8x10',属性)

    @staticmethod
    def 浅色16(属性:dict|None=None)->元素:
        '圆圈加八条放射短线'
        return 图标('light-16',属性)

    @staticmethod
    def 深色16(属性:dict|None=None)->元素:
        '一弯月牙'
        return 图标('dark-16',属性)

    @staticmethod
    def 跟随系统16(属性:dict|None=None)->元素:
        '显示器矩形，底部一段底座横线'
        return 图标('followsystem-16',属性)

    @staticmethod
    def 数据16(属性:dict|None=None)->元素:
        '圆柱叠层，右下角一个齿轮'
        return 图标('data-16',属性)

    @staticmethod
    def 队列14(属性:dict|None=None)->元素:
        '圆形气泡，左下角一条尾巴，内含两条横线'
        return 图标('queue-14',属性)

    @staticmethod
    def 列表笔16(属性:dict|None=None)->元素:
        '三行横线，右下角一支斜笔'
        return 图标('list-pen-16',属性)

    @staticmethod
    def 目标16(属性:dict|None=None)->元素:
        '断口圆环，右上一支斜箭'
        return 图标('goal-16',属性)

    @staticmethod
    def 技能16(属性:dict|None=None)->元素:
        '圆角方框内两条横线，右上角一颗四角星'
        return 图标('skill-16',属性)

    @staticmethod
    def 归档20(属性:dict|None=None)->元素:
        '箱子轮廓，中间一道横槽'
        return 图标('archive-20',属性)


图标属性=('size','class')#调用方与字形共用的两个键
