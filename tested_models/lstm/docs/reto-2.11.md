# Reto 2.11: Cinética de un solo enlace desde difusión de partículas

> Extractado de `notes/reto-hackathon3/02-fisica-descubrimiento.md` (traducción al español del catálogo oficial `Microscopy_Hackathon_3.csv`). La descripción oficial en inglés está en el `README.md` de este repo. Hackathon: 15-17 dic 2026, UMSS Cochabamba.

**Organizador:** Horacio Andrés Vargas Guzman (ICMAB)

**Reto:** Bacteriófagos como P22 y 9NA infectan bacterias entregando su ADN a través de las membranas externas de la célula hacia el citoplasma. Antes de la entrega del genoma, deben atravesar la capa rica en glicanos formada por las cadenas O-antígeno de los lipopolisacáridos (LPS). Estos fagos portan seis tailspikes triméricos que se unen y cortan cadenas de O-antígeno, ayudando a posicionar la partícula cerca de la membrana externa. La adhesión no requiere que los seis tailspikes estén involucrados simultáneamente. Este proceso puede caracterizarse incorporando LPS en una bicapa lipídica soportada y trackeando la adhesión, movimiento y desprendimiento de fagos. Mientras están adheridos, las partículas difunden lateralmente con las moléculas de LPS a las que están unidas. Se espera que su movilidad dependa del número de moléculas de LPS involucradas por partícula. Experimentalmente, las partículas exhiben movilidad relativamente alta inmediatamente después de la adhesión, se ralentizan considerablemente, y luego se vuelven más móviles antes de desprenderse.

**Entrada:** Trayectorias de fagos P22 y 9NA trackeados durante adhesión, movimiento y desprendimiento sobre una bicapa lipídica soportada que contiene LPS.

**Salida esperada:** Un pipeline de análisis que pueda inferir de forma fiable el número de enlaces fago-LPS simultáneos a partir de trayectorias virales y resolver eventos individuales de unión y pérdida de enlace en cada fibra de la cola, incluyendo pérdida de enlace por disociación o corte enzimático. La meta es habilitar la estimación de cinética de unión de molécula única solo a partir del movimiento de la partícula.

**Dataset y referencias:** https://zenodo.org/records/24957323 (compartido con el reto 1.26)

**Contacto:** hguzman@icmab.es