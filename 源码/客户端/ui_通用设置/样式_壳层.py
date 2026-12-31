'壳层的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式

__all__=['样式模块','所有样式']

样式模块='chrome'
前缀=f'[data-dsh-css="{样式模块}"]'

#触发行标签：壳层按钮管布局与颜色，标签只防止侧栏折叠交叉淡入时溢出
样式文本=f'''
{前缀}.triggerLabel{{ {样式({
    '溢出':'hidden','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'壳层样式',
}]
