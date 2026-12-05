# Diseño de interfaz: copias de los artefactos

Copias de dos artefactos de claude.ai, hechas el 2026-12-05 para que el agente de código pueda leerlas (el hook no abre enlaces con sesión iniciada). Sirven como entrada del cambio ODD `frontend-prototipo`. No son código de producto.

| Carpeta | Origen | Versión |
| --- | --- | --- |
| `ticketguia/` | Artefacto Design System «TicketGuía AI»: https://claude.ai/artifact/7TTkvhFJPQ2mg7nMwDPZP5 | v1.5.2 (`ticketguia/README.md` es el DESIGN.md) |
| `prototipo/` | Artefacto lienzo «Ariadna — prototipo»: https://claude.ai/artifact/SA9hCv1E51WPDJHJxJ72cQ | v1.5 (`canvas.json`) |

## Cómo leerlas
- Manda el SRS (`requisitos/SRS-logica-negocio.md`): si el sistema de diseño o el prototipo chocan con él, se avisa y no se resuelve en silencio.
- Los tableros `.dc.html` son **referencia visual**. Dependen de `support.js` y de las etiquetas `x-dc` y `x-import` del lienzo, que no existen fuera de él; no se copian esas etiquetas.
- El Mapa de páginas del prototipo es del 2026-10-05 y puede estar desactualizado frente a los tableros.
- `ticketguia/components/bundle.js` y `bundle.css` son los componentes y estilos del sistema (`window.TicketGuia`, 29 componentes); `tokens.css` y `tokens.json` son los tokens.

## Cambios respecto al original
Una sola sustitución mecánica, por la regla de `CLAUDE.md` de no escribir direcciones de correo reales: en cinco tableros, `@ejemplo.mx` y `@empresa.mx` pasan a `@alfa.example`, el dominio reservado que ya usan los datos sintéticos del repo. Los nombres de personas del prototipo son ficticios. Si hay que actualizar una copia, se vuelve a copiar del artefacto y se repite la sustitución. Nada más se editó.

## Archivos y huellas (SHA-256 de los bytes del archivo en esta carpeta)

| Archivo | SHA-256 | Nota |
| --- | --- | --- |
| `prototipo/Acceso.dc.html` | `6956a802467d19b0d734c11b9b6f4c5260d8237ff9997d85ddaef8698d4304e2` | Dominio de correo sustituido; sha del original `ad8b824e38fd1f2afc41f357ca29f4be7624183ec7ad7e36c04439b2e5215355` |
| `prototipo/Flujo.dc.html` | `171d48aeb088a103565baeeccb997a7f8b496461c413e4f07dd6f76b5e6971b7` |  |
| `prototipo/Main.dc.html` | `89ca1e292befa3ae0e5fcec50addd6280696f36ebe44a304ed897875e7f4b460` |  |
| `prototipo/Mapa.dc.html` | `485e403e0a3eb8a181c278ae13d054a494770d495a305851cd6b2891ba761a95` |  |
| `prototipo/Paginas.dc.html` | `a19af1bc828c1154d7855df1f0701e64321b4f791c24e6c6f5c593ceb20411c7` | Dominio de correo sustituido; sha del original `eaa6b798834294128c5ab1643df289915aaa3cfd1994240146d938228d727d49` |
| `prototipo/SesionCerrada.dc.html` | `824bbd1abb1249643ed4385a212f526c3fe70e3d1ddf9ac36f8ab466fb06b6fa` |  |
| `prototipo/Supervisor.dc.html` | `7194faabaeafca86e11ab7a513bb2748626a7883693c6c5965e73ac76e92a722` | Dominio de correo sustituido; sha del original `1e73c07eff8da7c569ad5cc48eca2c43830fa1ce4ed14d42954d2156c75c7f41` |
| `prototipo/TI.dc.html` | `bd36abb2831da04fb18c7e2baf9030c15557881b9b3d905c79a96dfcf45a763d` | Dominio de correo sustituido; sha del original `521171c7a427f1b5ec5a7154adfbbe180173aefb1f307e4932bb57f9e69ad99c` |
| `prototipo/Ticket.dc.html` | `2d9829dcc0817a10e0c6f286d3c731723509c478810f693e0115da77bf85bda4` | Dominio de correo sustituido; sha del original `8f3052d48b7a9e1c18086e075b35251e5546ef4185e795da311600d5c4bc20ae` |
| `prototipo/canvas.json` | `25455420b1013dfd25ef3d7746e0c37b295ecbeb57d246b73513d5186f55370b` |  |
| `ticketguia/README.md` | `4df4e95a73813ae6f7f1cb755fd99531a53c0d669353ab00879b4c0c22090938` |  |
| `ticketguia/api/components/AccessState.md` | `65817c3d22be80a149efb7b38baa4c61913a1d919194d057fe7e38b374749d41` |  |
| `ticketguia/api/components/Alert.md` | `16755d95b63327aada8d8061a744cafdf7f9db7b92ad062dcfdba274e7577a35` |  |
| `ticketguia/api/components/Bitacora.md` | `c90415239a2c297425690f238e998b3903f937a3a41d02d240c6a3aba279bd8d` |  |
| `ticketguia/api/components/Button.md` | `aa6ad240182cfd950294eec82018d7f8d5ea9a488fc431a227d1bad10b86896a` |  |
| `ticketguia/api/components/ChatMessage.md` | `04b63964fa31f2e2c81cedfb6fe0871bc37f6c089230377a3734bd7144f4b5f9` |  |
| `ticketguia/api/components/CheckChip.md` | `20fac96714eabfa07cf8d4dcae7957dbb61b65933b42a9f72b425c3ee0757984` |  |
| `ticketguia/api/components/Chip.md` | `1bd9393b82481c82003c00d98147990e2eb095f76c8dd6a7b5652be8bc2f76fa` |  |
| `ticketguia/api/components/CloseCheck.md` | `6563699aa2e34fb6471cdfa233a766087c2e8dd5e082193edef38d4d0b199037` |  |
| `ticketguia/api/components/FilterChip.md` | `1b45492de56ef50de902036fec51ad0eb592cc142f3447d4c6df4cd8fdbb84df` |  |
| `ticketguia/api/components/FolderCard.md` | `5a3ea547ba94ca32431247b12bacaef8df4f1100b2bc0596f40d78c85c6a6190` |  |
| `ticketguia/api/components/FormField.md` | `e8418e575bf2fc6b8ad6ddc270dbebcaea7f587956552db57d90ec647ba3a139` |  |
| `ticketguia/api/components/IncidentTable.md` | `46be2ccdafee4e50316aea5dcd93e6f28adf41e4d2f5f6dea02f07d2685a7b7a` |  |
| `ticketguia/api/components/Island.md` | `dc0eb5dced0907e69b60b829bca2e5b27452c0b51c29b33490cf5eb1ebb25a5a` |  |
| `ticketguia/api/components/NotificationEmail.md` | `60bcb150a065d5700698a90006ce4d93073fe7c7e9400e30e2635d41ad8a9ba1` |  |
| `ticketguia/api/components/OptionTile.md` | `738e2eb53f3af4f8686360276634b165d207ef6679c9c97b308edf37ada84ec1` |  |
| `ticketguia/api/components/ProfileMenu.md` | `a311894149ddd8d5ebf6b0427526db2bb7adac564c87e13bf1cfcc54ddfb5503` |  |
| `ticketguia/api/components/RecordCard.md` | `907800120864c2341918ea225be336b6fb5252f357aa708845a45a21cc6902d1` |  |
| `ticketguia/api/components/SegmentedControl.md` | `74ef67b438ceb4f79afd8cbcc80952fe8fc1b3b81970e7523d36e5be55e8cac8` |  |
| `ticketguia/api/components/ServiceCard.md` | `ba3e0112c6ff8375b84beac2b40baa9d003e7780ac2025949f5bb89d97faa706` |  |
| `ticketguia/api/components/SessionDialog.md` | `7be7810511535e7bf1612df411a41dad7633f9f6c8345f8dad124b29f592c723` |  |
| `ticketguia/api/components/SignIn.md` | `8304618561f0ac7d265d571e36fdb1722a7ad7f82230c9806e04655a41c3af5f` |  |
| `ticketguia/api/components/StatusPill.md` | `5693af97964211dd6cc67de055b6532e2985c09292288d44009151710f1e3058` |  |
| `ticketguia/api/components/Stepper.md` | `f42e23c9b1d0c255150417d94ae678f22c5f0cd3717490748a65aceb7b898368` |  |
| `ticketguia/api/components/SummaryRail.md` | `e54f156cc009f4253fb2ffb6621fbb0cbbad0ab7d0588d540c562569a78164f3` |  |
| `ticketguia/api/components/SummaryTile.md` | `473a0ba0063303f63515e6e23e8c33a372d81aae3c73b4fff671e9eaca4dc1b1` |  |
| `ticketguia/api/components/TicketTracker.md` | `8fc37f02b1e2610a1fa4f205d3952324aa2755f0e25c82775e1dbb3c3366492d` |  |
| `ticketguia/api/components/Tooltip.md` | `52edcf14453bf89970873b832c8e725dc1f23dcf40febcea5773e473c9bed0fd` |  |
| `ticketguia/api/components/TrackerCards.md` | `aa1d7070a79d241ce83517f7f1075dde2e252fa961fc60c4d2c06a3c2560bb79` |  |
| `ticketguia/api/components/UploadZone.md` | `4a377f02040cef6790d5b65ce100cae90f1b1cceecc5d49caa0b68a3a12bff14` |  |
| `ticketguia/api/tokens.md` | `7c686785c6da492c121b9038c70c2be0c3c43e3a7649e519b8d82439aafaf912` |  |
| `ticketguia/components/bundle.css` | `652b1b24942b5190fdb3b61f143e40ba717b99b7bab03ee812ffad4bdc7a14a4` |  |
| `ticketguia/components/bundle.js` | `29a526ced864ae7dc85a5db664dd3ab2c5aee33711eb5783605cbffee26f5d55` |  |
| `ticketguia/components/index.d.ts` | `24569dd91e6735f601990977debc264384ce9cc41ea98c04357ce378dcbc0d55` |  |
| `ticketguia/fonts/Figtree-400.woff2` | `8f98dd642986f1fa39c45b89665a57372897c235b36028e0e4a136e43dc5f8ab` |  |
| `ticketguia/fonts/Figtree-500.woff2` | `953a6a4294b1205a1b4d4b9e5529478e8c9e1c5a67a9aa24a551414cd85b6f51` |  |
| `ticketguia/fonts/Figtree-600.woff2` | `367d713287918784702563518f59239989da815c80d3c7337686b9816635a08b` |  |
| `ticketguia/fonts/Figtree-700.woff2` | `7ec4f08d09f91d349917dd6592f6aaae66d8fe1bbd58fa24707961e79236616e` |  |
| `ticketguia/fonts/IBMPlexMono-400.woff2` | `08949f728dc52d528e69b1667d15c89a5686a4ee9a296ff90983985f99c380f7` |  |
| `ticketguia/fonts/IBMPlexMono-500.woff2` | `01d285447409c8a588692162439a038b8cbd7871309ee20267b0d2d91c6e8e22` |  |
| `ticketguia/fonts/LTRemark-400.woff2` | `a2b193492ed43dff2953ac453f62e4898c53db57b7419562fa980696f75dd928` |  |
| `ticketguia/fonts/LTRemark-700.woff2` | `6df88217e9620724ec4c309e99a130e808f1007cdd174a595a039fd43ea9f29f` |  |
| `ticketguia/handoff/self-check.md` | `94b2c63f686bde511ed0f201f36148141d6ba4f16cf74e5de66b4f29817e9e35` |  |
| `ticketguia/tokens.css` | `7c4f449650a108f54a70c818592209fd157a163240525b46d83206451c78548e` |  |
| `ticketguia/tokens.json` | `60c46b8c32a8a7f5272def55bb2c8b9a7f79845ecd141acb2007398ad9cb0474` |  |
