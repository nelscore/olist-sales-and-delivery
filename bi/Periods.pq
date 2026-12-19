let
    Raw = Csv.Document(File.Contents("__CSV__"),[Delimiter=",", Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Raw),
    Selected = Table.SelectColumns(Promoted,{"ym","state","n","late","gmv","freight","paid","reviewed","stars"}),
    Typed = Table.TransformColumnTypes(Selected,{{"ym", type text},{"state",type text},{"n",Int64.Type},{"late",Int64.Type},{"gmv",Currency.Type},{"freight",Currency.Type},{"paid",Currency.Type},{"reviewed",Int64.Type},{"stars",type number}},"en-US"),
    Totals = Table.ReplaceValue(Typed,null,0,Replacer.ReplaceValue,{"paid","stars"})
in Totals
