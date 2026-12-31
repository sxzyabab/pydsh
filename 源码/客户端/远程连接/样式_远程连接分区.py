'远程连接分区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='远程连接分区'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.settings,{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
    '宽度':'100%','最大宽度':f'720{像素}','最小宽度':0,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.section{{ {样式({
    '容器类型':'inline-size','间距':f'12{像素}',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
})} }}

{前缀}.cardHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '弹性换行':'wrap','间距':f'12{像素}','最小宽度':0,
})} }}

{前缀}.methodTitle{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'22{像素}','字重':500,
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'24{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.intro{{ {样式({
    '外边距':0,'字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.section > .intro + .card{{ {样式({
    '块起始外边距':f'12{像素}',
})} }}

{前缀}.description,{前缀}.qrDetails,{前缀}.notice,{前缀}.warning,{前缀}.error{{ {样式({
    '外边距':0,'字号':f'13{像素}','行高':f'20{像素}',
    '溢出换行':'anywhere',
})} }}

{前缀}.description,{前缀}.qrDetails{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.card{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
    '最小宽度':0,'盒模型':'border-box','内边距':f'16{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-settings-card-stroke)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-alias-settings-card-fill'),
})} }}

{前缀}.cardBody{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}','最小宽度':0,
})} }}

{前缀}.symbol{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'240{像素}','最大宽度':'100%',
    '宽高比':'1 / 1','行向外边距':'auto',
})} }}

{前缀}.qr{{ {样式({
    '显示':'block','宽度':'100%','高度':'auto',
    '宽高比':'1 / 1','边框圆角':变量('dsw-radius-md'),
})} }}

{前缀}.field{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':0,'间距':f'12{像素}',
})} }}

{前缀}.placeholder{{ {样式({
    '可见性':'hidden',
})} }}

{前缀}.cardActions{{ {样式({
    '显示':'flex','主轴对齐':'flex-end','弹性换行':'wrap',
    '间距':f'8{像素}','最大宽度':'100%','行起始外边距':'auto',
})} }}

{前缀}.cardActions > button,{前缀}.linkRow > button,{前缀}.actions > button{{ {样式({
    '弹性':'none','空白':'nowrap',
})} }}

{前缀}.linkRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}','最小宽度':0,
})} }}

{前缀}.linkPreview{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性':1,'盒模型':'border-box',
    '高度':f'28{像素}','最小宽度':0,'溢出':'hidden',
    '内边距':f'0 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.linkUrl{{ {样式({
    '显示':'block','宽度':'100%','最小宽度':0,'溢出':'hidden',
    '空白':'nowrap','字号':f'13{像素}','行高':f'20{像素}',
    '遮罩图像':'linear-gradient(to right, var(--dsw-alias-label-primary) 55%, transparent 98%)',
})} }}

{前缀}.qrDetails{{ {样式({
    '显示':'flex','主轴对齐':'center','宽度':'100%',
    '块结束外边距':f'16{像素}',
})} }}

{前缀}.countdown{{ {样式({
    '弹性':'none','数字变体':'tabular-nums','空白':'nowrap',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性换行':'wrap','间距':f'8{像素}',
})} }}

{前缀}.caution{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}',
    '内边距':f'12{像素}',
    '边框':f'0.5{像素} solid color-mix(in srgb, var(--dsw-alias-state-warn-primary) 40%, transparent)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-state-warn-tertiary'),
})} }}

{前缀}.cautionIcon{{ {样式({
    '显示':'inline-flex','弹性':'none','上外边距':f'2{像素}',
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.cautionBody{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'4{像素}','最小宽度':0,
})} }}

{前缀}.warningList{{ {样式({
    '行起始内边距':'1.5em','列表标记类型':'decimal',
})} }}

{前缀}.cautionTitle{{ {样式({
    '外边距':0,'字号':f'13{像素}','行高':f'20{像素}','字重':500,
})} }}

{前缀}.error{{ {样式({
    '内边距':f'10{像素} 12{像素}','边框圆角':变量('dsw-radius-md'),
    '背景':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 10%, transparent)',
})} }}

{前缀}.loading,{前缀}.progress{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
})} }}

{前缀}.loading{{ {样式({'最小高度':f'160{像素}'})} }}

{前缀}.progress{{ {样式({'最小高度':f'32{像素}'})} }}

{前缀}.qrUrl{{ {样式({
    '显示':'block','最大宽度':'100%','内边距':f'12{像素}',
    '溢出换行':'anywhere','字号':f'12{像素}','行高':f'18{像素}',
    '断词':'break-all',
})} }}

@container (max-width: 480px){{
    {前缀}.cardHeader{{ {样式({
        '弹性方向':'column','交叉轴对齐':'stretch','间距':f'8{像素}',
    })} }}

    {前缀}.cardActions{{ {样式({
        '弹性方向':'column','交叉轴对齐':'stretch',
        '宽度':'100%','行起始外边距':0,
    })} }}

    {前缀}.cardActions > button{{ {样式({'宽度':'100%'})} }}

    {前缀}.actions{{ {样式({
        '弹性方向':'column','交叉轴对齐':'stretch',
    })} }}

    {前缀}.actions > button{{ {样式({'宽度':'100%'})} }}

    {前缀}.linkRow{{ {样式({
        '交叉轴对齐':'stretch','弹性方向':'column','间距':f'8{像素}',
    })} }}

    {前缀}.linkPreview{{ {样式({'弹性':'auto'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'远程连接分区样式',
}]
