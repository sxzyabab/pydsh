'用户文本的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式

__all__=['样式模块','所有样式']

样式模块='user-text'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'显示':'contents'})} }}

{前缀}.ellipsis{{ {样式({
    '显示':'block','最小宽度':0,'最大宽度':'100%',
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'用户文本样式',
}]
