'引用节点按字面显示，不再解释'
from pywebbridge.元素 import span
from ...客户端.ui_基础界面组件 import 组件

__all__=['已引用用户文本']


class 已引用用户文本(组件):
    '解码后的引用原文。基础界面里还没有引用预览，这里只按字面画出'
    根标签=span

    def 选根属性(自身):
        '引用预览标记；悬停标题是全文'
        文本=自身.取文本()
        return {
            'data-quote-preview':'',
            'title':文本,
        }

    def 生成界面描述(自身):
        '原文按字面交出'
        return 自身.取文本()

    def 取文本(自身):
        '从份额里的引用节点读原文'
        节点=自身.属性.get('node')
        数据=None if not isinstance(节点,dict) else 节点.get('data')
        if isinstance(数据,dict) and 数据.get('text') is not None:
            return str(数据.get('text'))
        return ''
