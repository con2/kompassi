import {
  MarkdownEditor,
  DateTimeInput,
  UploadedFileCards,
  PatternTextInput,
  TextArea,
} from "@con2/components";
import { makeInputId } from "@con2/components/helpers";
import Card from "react-bootstrap/Card";
import CardBody from "react-bootstrap/CardBody";
import type { Choice, Field, SingleSelectPresentation } from "./models";
import { SchemaForm } from "./SchemaForm";
import type { Translations } from "@/translations/en";
import { Fragment } from "react";

interface SchemaFormInputProps {
  field: Field;
  idPrefix?: string;
  namePrefix?: string;
  value?: any;
  readOnly?: boolean;
  messages: Translations["SchemaForm"];
  locale?: string;
}

const defaultRows = 8;

/** SchemaFormInput is responsible for rendering the actual input component. */
function SchemaFormInput({
  field,
  value,
  messages: t,
  idPrefix = "",
  namePrefix = "",
  readOnly: elementReadOnly = false,
  locale,
}: SchemaFormInputProps) {
  const { type, required, htmlType, readOnly: fieldReadOnly = false } = field;
  const readOnly = elementReadOnly || fieldReadOnly;
  const id = makeInputId(idPrefix, field);

  let { slug } = field;
  if (namePrefix) {
    slug = `${namePrefix}.${slug}`;
  }

  // TODO: make id unique in a deterministic fashion
  switch (type) {
    case "Spacer":
    case "Divider":
    case "StaticText":
      return null;
    case "SingleLineText": {
      const textInputProps = {
        className: "form-control",
        type: htmlType ?? "text",
        defaultValue: value,
        required,
        readOnly,
        id,
        name: slug,
        pattern: field.pattern,
        maxLength: field.maxLength,
      };

      // Only the custom validity message for pattern validation needs client-side
      // event handlers, so reach for the client component only when it is actually used.
      if (field.patternDescription) {
        return (
          <PatternTextInput
            {...textInputProps}
            patternDescription={field.patternDescription}
          />
        );
      }

      return <input {...textInputProps} />;
    }
    case "MultiLineText":
      // Only the character-count/custom-validity behavior needs client-side event
      // handlers, so reach for the client component only when maxLength is set.
      if (field.maxLength) {
        return (
          <TextArea
            id={id}
            name={slug}
            rows={field.rows ?? defaultRows}
            defaultValue={value}
            required={required}
            readOnly={readOnly}
            maxLength={field.maxLength}
            locale={locale ?? "fi"}
          />
        );
      }

      return (
        <textarea
          className="form-control"
          rows={field.rows ?? defaultRows}
          defaultValue={value}
          required={required}
          readOnly={readOnly}
          id={id}
          name={slug}
        />
      );
    case "MarkdownText":
      return (
        <MarkdownEditor
          id={id}
          name={slug}
          // null crashes the editor, and the backend stores unset values as null
          defaultValue={value ?? ""}
          required={required}
          readOnly={readOnly}
          rows={field.rows ?? defaultRows}
          locale={locale}
          maxLength={field.maxLength ?? undefined}
        />
      );
    case "NumberField":
    case "DecimalField":
      return (
        <input
          className="form-control"
          type="number"
          defaultValue={Number.isNaN(value) ? "" : value}
          required={required}
          readOnly={readOnly}
          id={id}
          name={slug}
          step={field.decimalPlaces ? 1 / 10 ** field.decimalPlaces : 1}
          inputMode={field.decimalPlaces ? "decimal" : "numeric"}
          min={field.minValue}
          max={field.maxValue}
          key={"" + value}
        />
      );
    case "SingleCheckbox":
    case "DimensionSingleCheckbox":
      return (
        <input
          className="form-check-input"
          type="checkbox"
          defaultChecked={!!value}
          required={required}
          disabled={readOnly}
          id={id}
          name={slug}
          key={"" + value}
        />
      );
    case "Tristate":
    case "SingleSelect":
    case "DimensionSingleSelect":
      let choices: Choice[];
      let presentation: SingleSelectPresentation;
      if (field.type === "Tristate") {
        choices = [
          { slug: "true", title: t.boolean.true },
          { slug: "false", title: t.boolean.false },
        ];
        presentation = "dropdown";
      } else {
        choices = field.choices || [];
        presentation = field.presentation || "radio";
      }

      switch (presentation) {
        case "dropdown":
          if (!field.required) {
            choices = [{ slug: "", title: "" }, ...choices];
          }

          // FIXME React 19 / Next 15 regression?
          // On AutoSelectForms, when onChange calls requestSubmit, defaultValue={value} does receive the new value
          // but the select still reverts to the original value from when the page was loaded.
          // As a workaround, key={value} forces the select to re-render.
          // It has the side effect of the select losing focus, which is not ideal.
          return (
            <select
              className="form-select"
              required={required}
              disabled={readOnly}
              id={id}
              name={slug}
              defaultValue={value}
              key={value}
            >
              {choices.map((choice) => (
                <option
                  value={choice.slug}
                  key={choice.slug}
                  disabled={choice.disabled}
                >
                  {choice.title}
                </option>
              ))}
            </select>
          );
        case "radio":
        default:
          // radio button group
          return (
            <Fragment key={value}>
              {choices.map((choice) => {
                const choiceId = makeInputId(idPrefix, field, choice);
                return (
                  <div key={choice.slug} className="mb-2">
                    <input
                      className="form-check-input"
                      type="radio"
                      required={required}
                      disabled={readOnly || choice.disabled}
                      id={choiceId}
                      name={slug}
                      value={choice.slug}
                      defaultChecked={choice.slug === value}
                    />{" "}
                    <label htmlFor={choiceId} className="form-check-label">
                      {choice.title}
                    </label>
                  </div>
                );
              })}
            </Fragment>
          );
      }
    case "MultiSelect":
    case "DimensionMultiSelect":
      // the checkboxes are uncontrolled, so they must be remounted to show a new value or new choices
      return (
        <Fragment key={JSON.stringify([value, field.choices])}>
          {field.choices?.map((choice) => {
            const name = `${slug}.${choice.slug}`;
            const choiceId = `${idPrefix}${idPrefix ? "-" : ""}${field.slug}-${
              choice.slug
            }`;
            return (
              <div key={choice.slug} className="mb-2">
                <input
                  className="form-check-input"
                  type="checkbox"
                  defaultChecked={value?.includes(choice.slug)}
                  disabled={readOnly}
                  id={choiceId}
                  name={name}
                />{" "}
                <label htmlFor={choiceId} className="form-check-label">
                  {choice.title}
                </label>
              </div>
            );
          })}
        </Fragment>
      );
    case "RadioMatrix":
      const questions = field.questions ?? [];
      return (
        <table key={JSON.stringify(value)} className="table table-striped">
          <thead>
            <tr>
              <th></th>
              {field.choices?.map((choice) => (
                <th key={choice.slug} scope="col">
                  {choice.title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {questions.map((question) => (
              <tr key={question.slug}>
                <td scope="row">{question.title}</td>
                {field.choices?.map((choice) => (
                  <td key={choice.slug}>
                    <input
                      className="form-check-input"
                      type="radio"
                      required={required}
                      disabled={readOnly}
                      name={`${slug}.${question.slug}`}
                      value={choice.slug}
                      defaultChecked={choice.slug === value?.[question.slug]}
                      title={`${choice.title}`}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
    case "FileUpload":
      if (readOnly) {
        return <UploadedFileCards urls={value} locale={locale} />;
      } else {
        // TODO what if readOnly or value but not both?
        return (
          <input
            className="form-control"
            type="file"
            id={id}
            name={slug}
            required={required}
            multiple={field.multiple}
          />
        );
      }
    case "DateField":
      return (
        <input
          className="form-control"
          type={"date"}
          defaultValue={value}
          required={required}
          readOnly={readOnly}
          id={id}
          name={slug}
          key={value}
        />
      );
    case "TimeField":
      return (
        <input
          className="form-control"
          pattern="[0-9]{1,2}:[0-9]{2}"
          defaultValue={value}
          required={required}
          readOnly={readOnly}
          id={id}
          name={slug}
          key={value}
        />
      );
    case "DateTimeField":
      return (
        <DateTimeInput
          id={id}
          name={slug}
          defaultValue={value}
          locale={locale ?? "fi"}
          required={required}
          readOnly={readOnly}
          dateRange={field.dateRange}
          key={value}
        />
      );
    case "MultiItemField":
      return (
        <Card className="mb-3" key={JSON.stringify(value)}>
          <CardBody>
            <SchemaForm
              fields={field.fields}
              idPrefix={`${id}`}
              namePrefix={slug}
              values={value}
              readOnly={readOnly}
              messages={t}
            />
          </CardBody>
        </Card>
      );
    default:
      const exhaustiveCheck: never = type;
      throw new Error(`Unknown field type ${exhaustiveCheck}`);
  }
}

export default SchemaFormInput;
