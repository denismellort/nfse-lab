# Arquitetura inicial

## Direção

O produto começa como um **monólito modular**. A prioridade é validar a
experiência do contador e do cliente antes de implementar integração fiscal.

Não haverá microsserviços, filas distribuídas ou infraestrutura complexa no
primeiro MVP.

## Módulos conceituais

1. **Identidade e acesso**
   - login;
   - usuário contador;
   - usuário cliente;
   - vínculo do usuário com empresa.

2. **Empresas**
   - cadastro administrado pelo escritório;
   - dados necessários para os presets;
   - estado ativo ou inativo.

3. **Presets**
   - pertencem a uma empresa;
   - são configurados pelo contador;
   - definem valores padrão e campos editáveis.

4. **Solicitações de emissão**
   - criadas pelo cliente a partir de um preset;
   - não são documentos fiscais no primeiro MVP;
   - possuem estados de rascunho, aguardando revisão, aprovada e devolvida.

5. **Revisão e histórico**
   - contador revisa a solicitação;
   - registra aprovação ou devolução;
   - cliente e contador consultam o histórico.

6. **Integração fiscal futura**
   - ficará atrás de uma interface interna;
   - não fará parte da primeira implementação;
   - será precedida por avaliação build-versus-reuse.

## Limites

- A interface web não conhece XML, XSD ou certificado.
- Regras fiscais não são inventadas pelo produto.
- A fonte oficial futura será o Sistema Nacional.
- A persistência e a stack serão escolhidas no plano técnico inicial, buscando
  instalação simples no Windows e boa assistência por agentes.
