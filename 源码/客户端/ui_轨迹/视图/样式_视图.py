'轨迹视图宿主的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量

__all__=['样式模块','所有样式']

样式模块='trajectory-view'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    变量('dsh-trajectory-toolbar-height'):'32px',
    '显示':'flex','弹性方向':'column','溢出':'hidden',
    '高度':'100%','最小高度':'0','宽度':'100%','盒模型':'border-box',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.ledger{{ {样式({
    '定位':'relative','层叠顺序':0,'隔离':'isolate',
    '显示':'flex','弹性':1,'最小高度':'0','最小宽度':'0','溢出':'hidden',
    变量('dsh-trajectory-bottom-clearance'):'calc(var(--dsh-composer-height, 152px) + 16px)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹视图样式',
}]
