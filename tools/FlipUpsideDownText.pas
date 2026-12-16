{ 把 PCB 顶层丝印上旋转角为 180 的文字（含位号、注释、封装内文字）转正为 0，
  并按包围盒把文字移回原位，使转正前后占据同一矩形。
  用法：AD 中 File > Run Script 运行 FlipTexts；或把过程体作为
  ScriptingSystem:RunScriptText 的 Text 参数执行。
  ONLY 非空时只处理文字内容等于 ONLY 的对象（试运行用）。 }

Procedure FlipTexts;
Var
    B, I, T, Owner : Object;
    R0, R1 : TCoordRect;
    N : Integer;
    ONLY : String;
Begin
    ONLY := '';
    B := PCBServer.GetCurrentPCBBoard;
    If B = Nil Then Exit;
    I := B.BoardIterator_Create;
    I.AddFilter_ObjectSet(MkSet(eTextObject));
    I.AddFilter_LayerSet(MkSet(eTopOverlay));
    I.AddFilter_Method(eProcessAll);
    PCBServer.PreProcess;
    N := 0;
    T := I.FirstPCBObject;
    While T <> Nil Do
    Begin
        If (Abs(T.Rotation - 180) < 0.01) And ((ONLY = '') Or (T.Text = ONLY)) Then
        Begin
            Owner := Nil;
            If T.InComponent Then Owner := T.Component;
            If Owner <> Nil Then Owner.BeginModify;
            R0 := T.BoundingRectangle;
            T.BeginModify;
            T.Rotation := 0;
            T.EndModify;
            R1 := T.BoundingRectangle;
            T.MoveByXY(R0.Left - R1.Left, R0.Bottom - R1.Bottom);
            T.GraphicallyInvalidate;
            If Owner <> Nil Then Owner.EndModify;
            N := N + 1;
        End;
        T := I.NextPCBObject;
    End;
    B.BoardIterator_Destroy(I);
    PCBServer.PostProcess;
    B.ViewManager_FullUpdate;
End;
