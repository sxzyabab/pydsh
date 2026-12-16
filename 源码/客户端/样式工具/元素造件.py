'标签表与类名拼接：节点还没交给桥之前的那点工具'
from pywebbridge.元素 import (
    a,blockquote,br,button,code,dd,delElement,details,div,dl,dt,em,
    h1,h2,h3,h4,h5,h6,header,hr,img,input,li,main,nav,ol,p,pre,
    section,select,small,span,strong,summary,sup,table,tbody,
    td,textarea,tfoot,th,thead,tr,ul,
)
from pywebbridge.元素.SVG import svg

__all__=['标签表','挂上样式模块','拼类']


################################ 标签表 ################################

标签表={
    'a':a,'blockquote':blockquote,'br':br,'button':button,'code':code,
    'dd':dd,'del':delElement,'details':details,'div':div,'dl':dl,'dt':dt,
    'em':em,'h1':h1,'h2':h2,'h3':h3,'h4':h4,'h5':h5,'h6':h6,
    'header':header,'hr':hr,'img':img,'input':input,'li':li,'main':main,
    'nav':nav,'ol':ol,'p':p,'pre':pre,'section':section,'select':select,
    'small':small,'span':span,'strong':strong,'summary':summary,'sup':sup,
    'svg':svg,'table':table,'tbody':tbody,'td':td,'textarea':textarea,
    'tfoot':tfoot,'th':th,'thead':thead,'tr':tr,'ul':ul,
}#标签名到构造器，新增标签只改这一处


def 挂上样式模块(节点,模块):
    '元素用官方类名，再用这个属性接上编译后的选择器。只给已经建好的活节点用'
    节点.setAttribute('data-dsh-css',模块)


def 拼类(*段):
    '拼出 class 文本。None、False 与空串丢掉，其余转字符串'
    留下=[]
    for 项 in 段:
        if 项 is None or 项 is False or 项=='':
            continue
        留下.append(str(项))
    return ' '.join(留下)
