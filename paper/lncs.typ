// Plantilla autocontenida con el formato Springer LNCS (Lecture Notes in Computer Science)
// según las instrucciones para autores de Springer (llncs.cls / splncs04):
//  - Bloque de texto 12.2 cm × 19.3 cm, fuente con serifa de 10 pt (Computer Modern).
//  - Título 14 pt en negrita centrado; autores 10 pt; instituciones 9 pt.
//  - Resumen y palabras clave en 9 pt con sangría a ambos lados.
//  - Encabezados: nivel 1 en 12 pt negrita ("1 Introduction"), nivel 2 en 10 pt negrita
//    ("1.1 …"), nivel 3 en línea, en cursiva.
//  - Leyendas de tablas arriba y de figuras abajo, en 9 pt; referencias numeradas splncs04.
// No depende de paquetes externos (compila sin conexión).

#let lncs(
  title: "",
  running-title: none,
  authors: (),
  institutes: (),
  abstract: [],
  keywords: (),
  bibliography-file: none,
  body,
) = {
  set document(title: title, author: authors.map(a => a.name))
  set page(
    paper: "a4",
    margin: (x: (210mm - 122mm) / 2, y: (297mm - 193mm) / 2),
    header: context {
      let p = counter(page).get().first()
      if p > 1 {
        set text(size: 8pt)
        if calc.even(p) [#p #h(1fr) #authors.map(a => a.name).join(", ")]
        else [#h(1fr) #(if running-title != none { running-title } else { title }) #h(1fr) #p]
      }
    },
    numbering: none,
  )
  set text(font: "New Computer Modern", size: 10pt, lang: "en")
  set par(justify: true, leading: 0.55em, spacing: 0.55em, first-line-indent: (amount: 1.5em, all: false))
  set math.equation(numbering: "(1)")
  show math.equation: set text(size: 10pt)

  set heading(numbering: "1.1")
  show heading.where(level: 1): it => {
    set text(size: 12pt, weight: "bold")
    block(above: 1.6em, below: 1.0em, sticky: true)[#if it.numbering != none [#counter(heading).display() #h(0.8em)]#it.body]
  }
  show heading.where(level: 2): it => {
    set text(size: 10pt, weight: "bold")
    block(above: 1.3em, below: 0.8em, sticky: true)[#counter(heading).display() #h(0.8em)#it.body]
  }
  show heading.where(level: 3): it => {
    set text(size: 10pt, weight: "regular", style: "italic")
    block(above: 1.0em, below: 0.6em, sticky: true)[#it.body.]
  }

  set figure(gap: 0.6em)
  show figure.caption: it => {
    set text(size: 9pt)
    set par(justify: true, first-line-indent: 0em)
    [*#it.supplement #context it.counter.display(it.numbering).* #it.body]
  }
  show figure.where(kind: table): set figure.caption(position: top)
  set table(inset: (x: 4pt, y: 2.2pt))
  show table: set text(size: 8pt)
  show table: set par(justify: false)
  show raw.where(block: true): set text(size: 7.5pt)
  show raw.where(block: true): block.with(inset: (x: 4pt, y: 3pt), stroke: (left: 0.5pt + gray), width: 100%)

  // Título, autores e instituciones.
  v(0.5em)
  align(center)[
    #block(text(size: 14pt, weight: "bold", title))
    #v(1.2em)
    #authors.enumerate().map(((i, a)) => [#a.name#super(str(a.inst))]).join(", ")
    #v(0.8em)
    #set text(size: 9pt)
    #institutes.enumerate().map(((i, inst)) => [#super(str(i + 1))#inst]).join(linebreak())
  ]
  v(1.4em)
  pad(x: 2.5em)[
    #set text(size: 9pt)
    #set par(first-line-indent: 0em)
    *Abstract.* #abstract
    #v(0.6em)
    *Keywords:* #keywords.join(" · ")
  ]
  v(0.8em)

  body

  if bibliography-file != none {
    show bibliography: set text(size: 9pt)
    bibliography(bibliography-file, title: "References", style: "springer-lecture-notes-in-computer-science")
  }
}
