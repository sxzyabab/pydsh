'''把主人对话接到页内目录对话框。

槽位占用者只声明一份目录浏览器子组件：份额逐轮换给它，
对话框自己的浏览状态留在它自己的实例上。
'''
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 组件
lazy from .异常 import 文件夹选择器浏览器错误
lazy from .目录浏览器组件 import 目录浏览器

__all__=['浏览目录流']


class 浏览目录流(组件):
    '''一个目录流洞的占用者：声明一份目录浏览器。

    两个洞各一份，互不共享本地状态。开与关靠标识区分：
    标识一变渲染器就换实例重建，关掉时旧实例连键盘层一起拆。
    '''
    __样式表__=()
    需要页面能力=True#子组件的对话框与定时都要页面能力

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)

    def 材料(自身)->dict:
        '交给目录浏览器的份额。四个回调缺一个都响亮失败'
        属性=自身.属性
        for 必备 in ('listDirectory','createDirectory','onPicked','onCancel'):
            if 必备 not in 属性:
                raise 文件夹选择器浏览器错误('目录浏览器份额缺少 '+必备)
        return {
            'open':属性.get('open') if 'open' in 属性 else False,
            'busy':属性.get('busy') if 'busy' in 属性 else False,
            'listDirectory':属性['listDirectory'],
            'createDirectory':属性['createDirectory'],
            'onPicked':属性['onPicked'],
            'onCancel':属性['onCancel'],
        }

    def 子组件(自身)->tuple:
        '对话框。开合写在标识里，关上时渲染器把整份实例撤掉'
        开='开' if 自身.材料()['open'] else '关'
        return (('目录浏览器:'+开,目录浏览器,自身.材料()),)

    def 渲染(自身)->object:
        '壳不占布局，对话框的坑放在这里'
        坑=自身.取坑('目录浏览器:'+('开' if 自身.材料()['open'] else '关'))
        if 坑 is None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)
