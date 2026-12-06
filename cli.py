"""Versión de consola del asistente (bucle de preguntas; escribe 'salir' para terminar).

    python cli.py
"""
from asistente import inicializar, responder


def main():
    print("Cargando Prisma (base vectorial + LLM)...")
    llm = inicializar()
    print("\nHola, soy Prisma, tu asesora en pensiones y en la reforma pensional.")
    print("Escribe tu pregunta. Para terminar escribe 'salir'.\n")

    historial = []
    while True:
        try:
            pregunta = input("Tú> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not pregunta:
            continue
        if pregunta.lower() in {"salir", "exit", "quit"}:
            break

        respuesta, traza = responder(pregunta, llm, historial)
        if not traza:
            print("\n  [tool] (ninguna: respondió sin consultar herramientas)")
        print(f"\nPrisma> {respuesta}\n")
        historial += [("user", pregunta), ("assistant", respuesta)]

    print("\nGracias por usar Prisma. ¡Hasta pronto!")


if __name__ == "__main__":
    main()
