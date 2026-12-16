'侧栏自动化任务入口的时钟。共享图标集没有这枚，按上游路径自画'
from ...ui_基础界面组件 import path,svg
from ...ui_基础界面组件 import 组件

__all__=['任务管理图标','画时钟描述']

def 画时钟描述(尺寸=16,类名=None):
    '一像素描边时钟的描述。颜色走 currentColor'
    属性={
        'width':str(尺寸),
        'height':str(尺寸),
        'viewBox':'0 0 16 16',
        'fill':'none',
        'aria-hidden':'true',
        'stroke-width':'1',
    }
    if isinstance(类名,str) and 类名!='':
        属性['class']=类名
    路=[]
    for 数据 in (
        'M8 14C11.3137 14 14 11.3137 14 8C14 4.68629 11.3137 2 8 2C4.68629 2 2 4.68629 2 8C2 11.3137 4.68629 14 8 14Z',
        'M8 4.31V8.46L11 10.08',
    ):
        路.append(path({'d':数据,'stroke':'currentColor'}))
    return svg(属性,*路)

class 任务管理图标(组件):
    '侧栏要的边长。无障碍名字由侧栏自己写'

    def 渲染(自身):
        '十六像素默认，按份额改'
        尺寸=16 if 自身.属性.get('size') is None else 自身.属性['size']
        return 画时钟描述(尺寸)
